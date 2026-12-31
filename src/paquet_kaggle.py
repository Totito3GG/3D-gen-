"""Cree projet6_kaggle.zip (code + scene COLMAP) a deposer comme Dataset prive sur Kaggle.

Le meme contenu est aussi decoupe en outils/kaggle_parties/partie_N.zip de moins de 9 Mo, pour un envoi en plusieurs fois.
"""
import zipfile

from .common import ROOT

scene = ROOT / "data/scene"
if not (scene / "sparse_txt/images.txt").exists():
    raise SystemExit("data/scene est absent : lancer d'abord le notebook 04a (COLMAP).")
fichiers = [p for d in ("src", "configs") for p in (ROOT / d).glob("*") if p.is_file()]
fichiers += [p for d in ("images", "sparse", "sparse_txt") for p in (scene / d).rglob("*") if p.is_file()]
fichiers.append(scene / "colmap.json")
with zipfile.ZipFile(ROOT / "projet6_kaggle.zip", "w", zipfile.ZIP_STORED) as z:
    for p in fichiers:
        z.write(p, p.relative_to(ROOT).as_posix())
print(f"projet6_kaggle.zip : {len(fichiers)} fichiers, {(ROOT / 'projet6_kaggle.zip').stat().st_size / 1e6:.0f} Mo")

parties = ROOT / "outils/kaggle_parties"
parties.mkdir(parents=True, exist_ok=True)
for p in parties.glob("partie_*.zip"):
    p.unlink()
lots, taille = [[]], 0
for p in fichiers:
    if taille + p.stat().st_size > 9e6 and lots[-1]:
        lots.append([])
        taille = 0
    lots[-1].append(p)
    taille += p.stat().st_size
for i, lot in enumerate(lots, 1):
    with zipfile.ZipFile(parties / f"partie_{i}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in lot:
            z.write(p, p.relative_to(ROOT).as_posix())
print(f"{len(lots)} parties, la plus grande : {max(p.stat().st_size for p in parties.glob('*.zip')) / 1e6:.1f} Mo")
