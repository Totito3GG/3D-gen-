"""Controle les photos du smartphone et les reduit : data/photos_brutes -> data/photos.

python -m src.check_photos [--max-size 1600]
"""
import argparse

import numpy as np
from PIL import Image, ImageOps

from .common import ROOT, outdir


def sharpness(im):
    """Variance du laplacien, calculee a taille fixe pour comparer les photos entre elles."""
    a = np.asarray(ImageOps.contain(im.convert("L"), (640, 640)), float)
    return (a[1:-1, :-2] + a[1:-1, 2:] + a[:-2, 1:-1] + a[2:, 1:-1] - 4 * a[1:-1, 1:-1]).var()


def main(src, dst, max_size):
    files = sorted(p for p in src.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")) if src.exists() else []
    if not files:
        raise SystemExit(f"Aucune photo JPG/PNG dans {src} (iPhone : exporter en JPG, pas en HEIC)")
    stats = []
    for p in files:
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        stats.append((p.name, sharpness(im), np.asarray(im.convert("L")).mean(), im.size))
        im.thumbnail((max_size, max_size), Image.LANCZOS)
        im.save(dst / f"{p.stem}.jpg", quality=95)  # reecrit sans metadonnees EXIF (dont le GPS)
    med_s, med_l = np.median([s[1] for s in stats]), np.median([s[2] for s in stats])
    bad = 0
    for name, s, l, _ in stats:
        why = (["floue"] if s < .4 * med_s else []) + (["exposition differente"] if abs(l - med_l) > 40 else [])
        if why:
            bad += 1
            print(f"A verifier : {name} ({', '.join(why)})")
    if len({s[3] for s in stats}) > 1:
        print("Attention : tailles/orientations differentes ; garder le meme zoom et le meme sens.")
    print(f"{len(files)} photos, {bad} a verifier. Objectif : 50 a 100.")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--max-size", type=int, default=1600)
    main(ROOT / "data/photos_brutes", outdir("data", "photos"), a.parse_args().max_size)
