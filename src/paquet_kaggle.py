"""Cree projet6_kaggle.zip (code + scene COLMAP) a deposer comme Dataset prive sur Kaggle."""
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
