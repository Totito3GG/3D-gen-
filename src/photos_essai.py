"""Fabrique de fausses photos texturees, pour tester COLMAP et la suite sans attendre les vraies."""
import numpy as np
from PIL import Image

from .common import outdir
from .scenes import _raycast, look_at


def bruit(p, table, f):
    q = p * f
    i = np.floor(q).astype(int)
    w = q - i
    w = w * w * (3 - 2 * w)
    out = 0
    for c in np.ndindex(2, 2, 2):
        k = (i + c) % table.shape[0]
        out = out + np.prod(np.where(c, w, 1 - w), 1)[:, None] * table[k[:, 0], k[:, 1], k[:, 2]]
    return out


def main(n=48, W=640, H=480):
    rng, dst = np.random.default_rng(42), outdir("data", "essai_photos")
    tables = [rng.random((64, 64, 64, 3)) for _ in range(3)]
    f = .95 * W
    u, v = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
    rays = np.stack([(u - W/2) / f, (v - H/2) / f, np.ones_like(u)], -1).reshape(-1, 3)
    for i in range(n):  # trois tours de n/3 vues, comme dans le guide
        tour, k = divmod(i, n // 3)
        az, el = 2 * np.pi * (k + tour / 3) / (n // 3), np.radians([18, 38, 60][tour])
        eye = 2.7 * np.array([np.cos(az)*np.cos(el), np.sin(az)*np.cos(el), np.sin(el)]) + [0, 0, .2]
        R, _ = look_at(eye, [0, 0, .2])
        d = rays @ R
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        c, t = _raycast(eye, d)
        ok = np.isfinite(t)
        p = eye + d[ok] * t[ok, None] + 7
        tex = sum(bruit(p, T, f) * a for T, f, a in zip(tables, (9, 23, 51), (.5, .35, .25)))
        c[ok] *= .3 + 1.2 * tex
        im = (c.clip(0, 1) * 255).astype(np.uint8).reshape(H, W, 3)
        Image.fromarray(im).save(dst / f"photo_{i:03d}.jpg", quality=94)
    print(n, "photos simulees dans", dst)


if __name__ == "__main__":
    main()
