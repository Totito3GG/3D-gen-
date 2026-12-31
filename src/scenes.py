"""Scenes de la partie B. Convention OpenCV/COLMAP : x droite, y bas, z devant ; x_cam = R x + t.

- synthetique : scene analytique rendue par lancer de rayons (verite terrain, aucun telechargement) ;
- COLMAP : photos reelles + modele exporte en texte (cameras.txt, images.txt, points3D.txt).
"""
from pathlib import Path

import numpy as np
from PIL import Image

from .common import ROOT


def look_at(eye, target, up=(0, 0, 1)):
    z = np.asarray(target, float) - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, up)
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z])
    return R, -R @ eye


def _raycast(o, d):
    """Sphere rouge, boite bleue a bandes et socle circulaire en damier ; renvoie couleur et distance."""
    best, nrm = np.full(len(d), np.inf), np.zeros_like(d)
    col = np.ones_like(d)
    def hit(t, ok, n, c):
        m = ok & (t > 1e-3) & (t < best)
        best[m], nrm[m], col[m] = t[m], n[m], c[m]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (0 - o[2]) / d[:, 2]
        p = o + t[:, None] * d
        chk = ((np.floor(p[:, 0] / .3) + np.floor(p[:, 1] / .3)) % 2)[:, None]
        hit(t, np.hypot(p[:, 0], p[:, 1]) < 1, np.tile([0., 0, 1], (len(d), 1)),
            chk * [.85, .8, .65] + (1 - chk) * [.2, .5, .4])
        c, r = np.array([-.35, -.2, .35]), .35
        b, q = d @ (o - c), ((o - c)**2).sum() - r*r
        t = -b - np.sqrt(b*b - q)
        hit(t, np.isfinite(t), (o + t[:, None] * d - c) / r, np.tile([.85, .25, .2], (len(d), 1)))
        lo, hi = np.array([.1, 0., 0.]), np.array([.6, .5, .8])
        a, e = (lo - o) / d, (hi - o) / d
        near, far = np.minimum(a, e), np.maximum(a, e)
        k, t = near.argmax(1), near.max(1)
        n = np.zeros_like(d)
        n[np.arange(len(d)), k] = -np.sign(d[np.arange(len(d)), k])
        s = (np.floor((o + t[:, None] * d)[:, 2] / .16) % 2)[:, None]
        hit(t, t < far.min(1), n, s * [.25, .4, .85] + (1 - s) * [.9, .75, .3])
    light = np.array([.4, -.5, .77])
    shade = .45 + .55 * np.clip(nrm @ light, 0, 1)
    ok = np.isfinite(best)
    return np.where(ok[:, None], col * shade[:, None], 1.), best


def synthetic(cfg):
    rng, S = np.random.default_rng(cfg["seed"]), cfg["size"]
    n = cfg["n_train"] + cfg["n_test"]
    f, ss = 1.2 * S, 3
    K = np.array([[f, 0, S/2], [0, f, S/2], [0, 0, 1]])
    g = (np.arange(S * ss) + .5) / ss
    u, v = np.meshgrid(g, g)
    rays = np.stack([(u - S/2) / f, (v - S/2) / f, np.ones_like(u)], -1).reshape(-1, 3)
    imgs, Rs, ts, cloud, colors = [], [], [], [], []
    for i in range(n):
        az, el = i * 2.39996, np.arcsin(.2 + .7 * (i + .5) / n)  # spirale reguliere
        eye = 3 * np.array([np.cos(az)*np.cos(el), np.sin(az)*np.cos(el), np.sin(el)]) + [0, 0, .25]
        R, t = look_at(eye, [0, 0, .25])
        d = rays @ R
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        c, dist = _raycast(eye, d)
        imgs.append(c.reshape(S, ss, S, ss, 3).mean((1, 3)))
        Rs.append(R)
        ts.append(t)
        ok = rng.choice(np.flatnonzero(np.isfinite(dist)), 200)
        cloud.append(eye + d[ok] * dist[ok, None])
        colors.append(c[ok])
    # points bruites : imitent le nuage epars que COLMAP fournirait
    cloud, colors = np.concatenate(cloud), np.concatenate(colors)
    pick = rng.choice(len(cloud), cfg["init_points"], replace=False)
    test = np.zeros(n, bool)
    test[np.linspace(0, n - 1, cfg["n_test"]).astype(int)] = True
    return dict(images=np.stack(imgs), R=np.stack(Rs), t=np.stack(ts), K=np.tile(K, (n, 1, 1)), test=test,
                points=cloud[pick] + rng.normal(0, .02, (len(pick), 3)), colors=colors[pick], up=np.array([0., 0, 1]))


def quat_to_R(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)],
                     [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def colmap(cfg):
    """Lit <scene>/images et <scene>/sparse_txt (images deja corrigees de la distorsion)."""
    root = ROOT / cfg["scene"]
    def lines(name):
        return [l for l in (root / "sparse_txt" / name).read_text(encoding="utf8").splitlines() if not l.startswith("#")]
    cams = {}
    for l in lines("cameras.txt"):
        i, model, w, h, *p = l.split()
        p = [float(x) for x in p]
        if model == "SIMPLE_PINHOLE":
            p = [p[0], p[0], p[1], p[2]]
        elif model != "PINHOLE":
            raise ValueError(f"camera {model} : lancer d'abord colmap image_undistorter")
        cams[i] = (int(w), int(h), p)
    views = []
    for l in lines("images.txt")[::2]:  # une ligne sur deux : la seconde contient les points 2D
        _, *qt, cam, name = l.split(maxsplit=9)
        views.append((name, cam, np.array(qt, float)))
    imgs, Rs, ts, Ks = [], [], [], []
    for name, cam, qt in sorted(views, key=lambda v: v[0]):
        w, h, (fx, fy, cx, cy) = cams[cam]
        im = Image.open(root / "images" / name).convert("RGB")
        s = min(1, cfg["size"] / max(im.size))
        W, H = round(im.width * s), round(im.height * s)
        imgs.append(np.asarray(im.resize((W, H), Image.LANCZOS)) / 255.)
        Ks.append([[fx*W/w, 0, cx*W/w], [0, fy*H/h, cy*H/h], [0, 0, 1]])
        Rs.append(quat_to_R(qt[:4]))
        ts.append(qt[4:])
    P = np.array([l.split()[1:7] for l in lines("points3D.txt") if l.strip()], float)
    if len(P) > cfg["init_points"]:
        P = P[np.random.default_rng(cfg["seed"]).choice(len(P), cfg["init_points"], replace=False)]
    Rs, ts = np.stack(Rs), np.stack(ts)
    # echelle normalisee : les hyperparametres restent valables d'une capture a l'autre
    pos = -np.einsum("nji,nj->ni", Rs, ts)
    c = np.median(P[:, :3], 0)
    s = 3 / np.median(np.linalg.norm(pos - c, axis=1))
    up = -Rs[:, 1].mean(0)
    return dict(images=imgs, R=Rs, t=s * (ts + Rs @ c), K=np.array(Ks), points=(P[:, :3] - c) * s,
                colors=P[:, 3:] / 255., test=np.arange(len(Rs)) % cfg["test_every"] == 0, up=up / np.linalg.norm(up))


def load_scene(cfg):
    return synthetic(cfg) if cfg["scene"] == "synthetic" else colmap(cfg)
