"""Tire d'une video 60 a 80 images nettes, reparties dans le temps.

python -m src.extraire_video ma_video.mp4 [--nombre 80] [--sortie data/photos_brutes]
La video est coupee en tranches egales ; on garde l'image la plus nette de chaque tranche.
"""
import argparse
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

from .check_photos import sharpness
from .common import ROOT


def main(video, nombre, sortie):
    if sortie.exists() and any(sortie.iterdir()):
        raise SystemExit(f"{sortie} n'est pas vide : choisir un autre dossier ou le vider.")
    sortie.mkdir(parents=True, exist_ok=True)
    lecteur = imageio_ffmpeg.read_frames(str(video))
    info = next(lecteur)
    l, h = info["size"]
    total = info["duration"] * info["fps"]
    if total < nombre:
        raise SystemExit(f"video trop courte : {total:.0f} images")
    meilleure, tranche, n, scores = (-1, None), 0, 0, []

    def garder():
        Image.fromarray(meilleure[1]).save(sortie / f"image_{tranche:03d}.jpg", quality=97)
        scores.append(meilleure[0])

    for i, brut in enumerate(lecteur):
        t = min(int(i * nombre / total), nombre - 1)
        if t != tranche and meilleure[1] is not None:
            garder()
            meilleure, tranche = (-1, None), t
        im = np.frombuffer(brut, np.uint8).reshape(h, l, 3)
        s = sharpness(Image.fromarray(im))
        if s > meilleure[0]:
            meilleure = (s, im)
        n += 1
    garder()
    print(f"{len(scores)} images {l} x {h} tirees de {n} ({info['duration']:.0f} s), nettete mediane {np.median(scores):.0f}, minimum {min(scores):.0f}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("video")
    a.add_argument("--nombre", type=int, default=80)
    a.add_argument("--sortie", default="data/photos_brutes")
    a = a.parse_args()
    main(Path(a.video), a.nombre, ROOT / a.sortie)
