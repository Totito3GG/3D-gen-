"""Partie B : lecture des PLY, versions compressees, mesures, figures et video.

Les quatre versions du guide (original, elague, leger, compresse) sont mesurees par le meme code, sur les
memes photos de test, a la meme resolution et sur la meme machine.
"""
import csv
import subprocess
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from .common import ROOT
from .gaussians import render_torch
from .metrics import psnr, ssim

COLONNES = ["version", "psnr", "ssim", "lpips", "fps", "taille_mo", "nb_gaussiennes", "vram_go"]


# ---------- modeles ----------

def lire_ply(path, device="cpu"):
    """Lit un PLY 3DGS binaire, quel que soit l'ordre des colonnes et le degre des harmoniques."""
    raw = Path(path).read_bytes()
    fin = raw.index(b"end_header\n") + len(b"end_header\n")
    head = raw[:fin].decode().splitlines()
    assert "format binary_little_endian 1.0" in head, "PLY binaire attendu"
    n = next(int(l.split()[2]) for l in head if l.startswith("element vertex"))
    props = [l.split() for l in head if l.startswith("property")]
    assert all(p[1] == "float" for p in props), "colonnes float32 attendues"
    noms = {p[2]: i for i, p in enumerate(props)}
    a = np.frombuffer(raw, "<f4", n * len(props), fin).reshape(n, -1)
    def col(*k): return torch.tensor(a[:, [noms[x] for x in k]], device=device)
    nr = sum(k.startswith("f_rest_") for k in noms)
    dc = col("f_dc_0", "f_dc_1", "f_dc_2")[:, None]
    # f_rest est range par couleur : tous les rouges, puis les verts, puis les bleus
    rest = col(*[f"f_rest_{i}" for i in range(nr)]).view(n, 3, nr // 3).transpose(1, 2) if nr else dc[:, :0]
    return {"xyz": col("x", "y", "z"), "scale": col("scale_0", "scale_1", "scale_2"),
            "rot": col("rot_0", "rot_1", "rot_2", "rot_3"), "opacity": col("opacity")[:, 0],
            "sh": torch.cat([dc, rest], 1)}


def couleurs_sh(sh, d):
    """Couleur RGB vue depuis les directions unitaires d (camera -> gaussienne), degres 0 a 3."""
    x, y, z = d.unbind(1)
    b = [torch.full_like(x, .28209479),
         -.48860251*y, .48860251*z, -.48860251*x,
         1.09254843*x*y, -1.09254843*y*z, .31539157*(3*z*z - 1), -1.09254843*x*z, .54627422*(x*x - y*y),
         -.59004359*y*(3*x*x - y*y), 2.89061144*x*y*z, -.45704580*y*(5*z*z - 1), .37317633*z*(5*z*z - 3),
         -.45704580*x*(5*z*z - 1), 1.44530572*z*(x*x - y*y), -.59004359*x*(x*x - 3*y*y)]
    return ((torch.stack(b[:sh.shape[1]], 1)[..., None] * sh).sum(1) + .5).clamp_min(0)


def rendu(g, vue, bg, moteur):
    R, t, K, W, H = vue
    if moteur == "torch":
        d = torch.nn.functional.normalize(g["xyz"] + R.T @ t, dim=1)
        return render_torch(g, R, t, K, W, H, bg, couleurs_sh(g["sh"], d))
    from gsplat import rasterization
    m = torch.eye(4, device=R.device)
    m[:3, :3], m[:3, 3] = R, t
    im, _, _ = rasterization(g["xyz"], g["rot"], g["scale"].exp(), torch.sigmoid(g["opacity"]), g["sh"], m[None], K[None],
                             W, H, sh_degree=int(g["sh"].shape[1] ** .5) - 1, packed=False,
                             backgrounds=torch.full((1, 3), float(bg), device=R.device))
    return im[0]


# ---------- vues ----------

def vues_gsplat(scene, exemples, device):
    """Vues dans le repere normalise de simple_trainer.py : (entrainement, test)."""
    import sys
    sys.path.insert(0, str(exemples))
    from datasets.colmap import Dataset, Parser
    p = Parser(data_dir=str(scene), factor=1, normalize=True, test_every=8)
    def lire(split):
        out = []
        for d in Dataset(p, split=split):
            m = torch.linalg.inv(d["camtoworld"]).to(device)
            im = d["image"].to(device) / 255
            out.append(((m[:3, :3], m[:3, 3], d["K"].to(device), im.shape[1], im.shape[0]), im))
        return out
    return lire("train"), lire("val")


def repere(vues):
    """Centre vise par les cameras, direction du haut, distance et elevation medianes."""
    R = torch.stack([v[0] for v, _ in vues]).double().cpu().numpy()
    t = torch.stack([v[1] for v, _ in vues]).double().cpu().numpy()
    pos, axe = -np.einsum("nji,nj->ni", R, t), R[:, 2]
    P = np.eye(3) - axe[:, :, None] * axe[:, None]
    centre = np.linalg.solve(P.sum(0), np.einsum("nij,nj->i", P, pos))
    # normale au plan des axes horizontaux des cameras : le telephone est tenu droit
    haut = np.linalg.svd(R[:, 0])[2][-1]
    haut *= np.sign(-(R[:, 1] @ haut).sum())
    dist = np.median(np.linalg.norm(pos - centre, axis=1))
    elev = np.arcsin(np.clip(np.median((pos - centre) @ haut) / dist, -1, 1))
    return centre, haut, float(dist), float(elev)


def isoler(ply, vues, sortie, rayon):
    """Copie le PLY en ne gardant que la boule centree sur l'objet ; renvoie son centre. rayon : en distances mediane camera-centre.

    Sert a la demo : le decor lointain est mal reconstruit, cache parfois l'objet et montre un lieu prive.
    """
    raw = Path(ply).read_bytes()
    fin = raw.index(b"end_header\n") + len(b"end_header\n")
    head = raw[:fin].decode()
    ligne = next(l for l in head.splitlines() if l.startswith("element vertex"))
    n = int(ligne.split()[2])
    a = np.frombuffer(raw, "<f4", offset=fin).reshape(n, -1)
    xyz = lire_ply(ply)["xyz"].numpy()
    centre, _, dist, _ = repere(vues)
    for _ in range(20):  # les cameras ne visent pas exactement l'objet : on suit la zone la plus dense
        centre = np.median(xyz[np.linalg.norm(xyz - centre, axis=1) < .4 * dist], 0)
    garde = (np.linalg.norm(xyz - centre, axis=1) < rayon * dist) & (np.exp(lire_ply(ply)["scale"].numpy()).max(1) < .15 * dist)
    Path(sortie).write_bytes(head.replace(ligne, f"element vertex {garde.sum()}").encode() + a[garde].tobytes())
    return centre.astype(float)


# ---------- compression (splat-transform) ----------

def outil():
    local = ROOT / "outils/node_modules/@playcanvas/splat-transform/bin/cli.mjs"
    if not local.exists():
        raise SystemExit("splat-transform absent : npm install --prefix outils @playcanvas/splat-transform")
    try:
        from nodejs_wheel.executable import node  # Kaggle/Colab : Node fourni par pip
        return lambda a: node([str(local), *a], return_completed_process=True, capture_output=True, text=True)
    except ImportError:
        return lambda a: subprocess.run(["node", str(local), *a], capture_output=True, text=True, encoding="utf8", errors="replace")


def transformer(*args):
    r = outil()(["-q", "-w", *map(str, args)])
    if r.returncode:
        raise RuntimeError(f"splat-transform {args}\n{r.stdout}\n{r.stderr}")


def compresser(original, dossier):
    """Renvoie {version: (PLY a mesurer, fichier dont on mesure la taille)}."""
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    transformer(original, "-N", "-V", "opacity,gt,0.05", "--ply-inria", d / "elague.ply")
    transformer(d / "elague.ply", "-H", "1", "--ply-inria", d / "leger.ply")
    transformer("-g", "cpu", d / "leger.ply", d / "compresse.sog")
    transformer(d / "compresse.sog", "--ply-inria", d / "relu.ply")
    return {"original": (original, original), "elague": (d / "elague.ply",) * 2, "leger": (d / "leger.ply",) * 2,
            "compresse": (d / "relu.ply", d / "compresse.sog")}


# ---------- mesures ----------

class Lpips:
    """Reseau AlexNet, comme simple_trainer.py. Non calculable sur des images de moins de 32 pixels."""

    def __init__(self, device):
        from torchmetrics.image.lpip import LearnedPerceptualImagePatchSimilarity
        self.m = LearnedPerceptualImagePatchSimilarity(net_type="alex", normalize=True).to(device)

    def __call__(self, a, b):
        return self.m(a.permute(2, 0, 1)[None], b.permute(2, 0, 1)[None]).item()


@torch.no_grad()
def mesurer(versions, tests, bg, moteur, vram_go, sortie, lpips=True, tours=9):
    """Mesure chaque version et ecrit metriques.csv. Renvoie les lignes et les modeles charges."""
    dev = tests[0][1].device
    lp = Lpips(dev) if lpips else lambda a, b: float("nan")
    modeles = {k: lire_ply(p, dev) for k, (p, _) in versions.items()}
    lignes = []
    for nom, g in modeles.items():
        s = [(psnr(r, im).item(), ssim(r, im).item(), lp(r, im))
             for r, im in ((rendu(g, v, bg, moteur).clamp(0, 1), im) for v, im in tests)]
        lignes.append(dict(zip(COLONNES, [nom, *np.mean(s, 0), 0, versions[nom][1].stat().st_size / 1e6, len(g["xyz"]), vram_go])))
    temps = []
    for _ in range(tours + 1):  # versions alternees ; premier tour = chauffe
        ligne = []
        for g in modeles.values():
            t = time.perf_counter()
            for v, _ in tests:
                rendu(g, v, bg, moteur)
            if dev.type == "cuda":
                torch.cuda.synchronize()
            ligne.append((time.perf_counter() - t) / len(tests))
        temps.append(ligne)
    for l, t in zip(lignes, np.median(temps[1:], 0)):
        l["fps"] = 1 / t
    sortie.mkdir(parents=True, exist_ok=True)
    with open(sortie / "metriques.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, COLONNES)
        w.writeheader()
        w.writerows({k: round(v, 5) if isinstance(v, float) else v for k, v in l.items()} for l in lignes)
    return lignes, modeles


def cote_a_cote(fichier):
    """Place les deux lignes d'une planche l'une a cote de l'autre si les images sont en hauteur."""
    from PIL import Image
    im = Image.open(fichier).convert("RGB")
    W, H = im.size
    if H <= W:
        return
    blanc = [y for y in range(H // 3, 2 * H // 3) if np.asarray(im.crop((0, y, W, y + 1))).min() > 250]
    m = (blanc[0] + blanc[-1]) // 2 if blanc else H // 2
    h = max(m, H - m)
    sortie = Image.new("RGB", (2 * W, h), "white")
    sortie.paste(im.crop((0, 0, W, m)), (0, h - m))
    sortie.paste(im.crop((0, m, W, H)), (W, h - H + m))
    sortie.save(fichier)


@torch.no_grad()
def figures(modeles, tests, bg, moteur, sortie, reference="Vraie photo (test)"):
    a, b = modeles["original"], modeles["compresse"]
    notes = [psnr(rendu(b, v, bg, moteur).clamp(0, 1), im).item() for v, im in tests]
    ordre = np.argsort(notes)

    def planche(indices, nom, erreur):
        titres = [reference, "Original", "Compressé"] + (["Erreur du compressé"] if erreur else [])
        H, W = tests[0][1].shape[:2]
        fig, ax = plt.subplots(len(indices), len(titres), figsize=(3 * len(titres), 3 * H / W * len(indices) + .4), squeeze=False)
        for ligne, i in zip(ax, indices):
            v, im = tests[i]
            ims = [im, rendu(a, v, bg, moteur).clamp(0, 1), rendu(b, v, bg, moteur).clamp(0, 1)]
            if erreur:
                ims.append((ims[2] - im).abs().mean(2))
            for x, y in zip(ligne, ims):
                x.imshow(y.cpu().numpy(), cmap="magma", vmin=0, vmax=.4)
                x.set(xticks=[], yticks=[])
            ligne[0].set_ylabel(f"vue de test {i + 1}\n{notes[i]:.1f} dB", fontsize=9)
        for x, t in zip(ax[0], titres):
            x.set_title(t, fontsize=10)
        fig.tight_layout()
        fig.savefig(sortie / f"{nom}.png", dpi=130)
        plt.close(fig)

    m = len(ordre) // 2
    planche(ordre[m:m + 2], "comparaison", False)  # vues de qualite mediane, pas les meilleures
    cote_a_cote(sortie / "comparaison.png")
    planche(ordre[:3], "echecs", True)


def figure_cameras(train, test, xyz, sortie):
    """Positions des cameras, dans un repere redresse et centre sur l'objet."""
    c, haut, dist, _ = repere(train)
    a = np.cross(haut, [1, 0, 0] if abs(haut[0]) < .9 else [0, 1, 0])
    a /= np.linalg.norm(a)
    base = np.stack([a, np.cross(haut, a), haut])
    def place(p): return (p - c) @ base.T / dist
    def pos(vues): return place(np.stack([(-v[0].T @ v[1]).cpu().numpy() for v, _ in vues]))
    p = place(xyz.cpu().numpy())
    p = p[np.linalg.norm(p, axis=1) < .8]
    p = p[np.random.default_rng(0).permutation(len(p))[:4000]]
    fig = plt.figure(figsize=(6, 4.6))
    ax = fig.add_subplot(projection="3d")
    ax.scatter(*p.T, s=1, c="#9aa5a0")
    ax.scatter(*pos(train).T, s=22, c="#0b7a5b", label="entraînement")
    ax.scatter(*pos(test).T, s=30, c="#c2571a", marker="s", label="test")
    ax.set_aspect("equal")
    ax.set(xticklabels=[], yticklabels=[], zticklabels=[])
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout(pad=.3)
    fig.savefig(sortie / "cameras.png", dpi=150)
    plt.close(fig)


@torch.no_grad()
def orbite(g, vues, bg, moteur, fichier, duree=12, ips=30, taille=None, cible=None):
    """Video d'un tour complet autour de l'objet."""
    import imageio_ffmpeg
    centre, haut, dist, elev = repere(vues)
    centre = centre if cible is None else cible
    (_, _, K, W, H), im = vues[0]
    s = (taille or W) / W
    W2, H2 = int(W * s) // 16 * 16, int(H * s) // 16 * 16
    K2 = K.clone()
    K2[0] *= W2 / W
    K2[1] *= H2 / H
    a = np.cross(haut, [1, 0, 0] if abs(haut[0]) < .9 else [0, 1, 0])
    a /= np.linalg.norm(a)
    b = np.cross(haut, a)
    from .scenes import look_at
    w = imageio_ffmpeg.write_frames(str(fichier), (W2, H2), fps=ips, codec="libx264", quality=8)
    w.send(None)
    for az in np.linspace(0, 2 * np.pi, duree * ips, endpoint=False):
        oeil = centre + dist * (np.cos(elev) * (np.cos(az) * a + np.sin(az) * b) + np.sin(elev) * haut)
        R, t = (torch.tensor(x, dtype=torch.float32, device=im.device) for x in look_at(oeil, centre, haut))
        x = rendu(g, (R, t, K2, W2, H2), bg, moteur).clamp(0, 1)
        w.send((x * 255).byte().cpu().numpy().tobytes())
    w.close()


# ---------- page HTML ----------

def page_html(ply, vues, sortie, travail, bg, cible=None):
    """Visionneuse autonome, objet centre et redresse, camera de depart a la place du photographe."""
    from .common import save_json
    centre, (x, y, z), dist, elev = repere(vues)
    centre = centre if cible is None else cible
    # deux rotations simples amenent le haut de la scene sur -y (convention des PLY 3DGS)
    # splat-transform agit dans le repere du moteur, tourne de 180 deg autour de z par rapport au PLY :
    # les composantes x et y des translations et l'angle autour de x changent donc de signe
    ax = -np.degrees(np.arctan2(-z, y))
    az = -90 - np.degrees(np.arctan2(np.hypot(y, z), x))
    ech = 3 / dist
    droit = Path(travail) / "redresse.ply"
    transformer(ply, "-t", ",".join(f"{c:.6f}" for c in centre * [1, 1, -1]), "-r", f"{ax:.5f},0,0", "-r", f"0,0,{az:.5f}",
                "-s", f"{ech:.6f}", "--ply-inria", droit)
    fov = float(np.degrees(2 * np.arctan(vues[0][0][4] / 2 / vues[0][0][2][1, 1].item())))
    non = {"enabled": False}
    reglages = {
        "version": 2, "tonemapping": "none", "highPrecisionRendering": False, "background": {"color": [bg] * 3},
        "postEffectSettings": {
            "sharpness": {**non, "amount": 0}, "bloom": {**non, "intensity": 1, "blurLevel": 2},
            "grading": {**non, "brightness": 1, "contrast": 1, "saturation": 1, "tint": [1, 1, 1]},
            "vignette": {**non, "intensity": .5, "inner": .3, "outer": .75, "curvature": 1},
            "fringing": {**non, "intensity": .5}},
        "animTracks": [], "annotations": [], "startMode": "default",
        "cameras": [{"initial": {"position": [0, 3.8 * np.sin(elev), 3.8 * np.cos(elev)], "target": [0, 0, 0], "fov": fov}}]}
    save_json(Path(travail) / "reglages.json", reglages)
    transformer("-g", "cpu", "--viewer-settings", Path(travail) / "reglages.json", droit, sortie)
