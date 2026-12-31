"""Retrouve les cameras a partir des photos (pip install pycolmap, fonctionne sans GPU).

python -m src.run_colmap [--photos data/photos] [--scene data/scene]
Sortie : <scene>/images, <scene>/sparse (binaire, pour gsplat), <scene>/sparse_txt, <scene>/colmap.json
"""
import argparse
import shutil

import pycolmap

from .common import ROOT, save_json


def main(photos, scene):
    total = len([p for p in photos.glob("*") if p.is_file()]) if photos.exists() else 0
    if not total:
        raise SystemExit(f"{photos} est vide : lancer d'abord python -m src.check_photos")
    if scene.exists():
        if any(scene.iterdir()) and not (scene / "travail").exists():
            raise SystemExit(f"{scene} n'a pas ete cree par ce script : choisir un autre dossier.")
        shutil.rmtree(scene)  # sortie generee, recreee a chaque lancement
    work = scene / "travail"
    (work / "sparse").mkdir(parents=True)
    base = work / "database.db"
    pycolmap.set_random_seed(42)
    pycolmap.extract_features(base, photos, camera_mode=pycolmap.CameraMode.SINGLE)
    pycolmap.match_exhaustive(base)
    modeles = pycolmap.incremental_mapping(base, photos, work / "sparse")
    if not modeles:
        raise SystemExit("COLMAP n'a rien reconstruit : il faut plus de recouvrement et de texture.")
    m = max(modeles.values(), key=lambda r: r.num_reg_images())
    (work / "meilleur").mkdir()
    m.write(work / "meilleur")
    opt = pycolmap.UndistortCameraOptions()
    opt.max_image_size = 1600
    pycolmap.undistort_images(scene, work / "meilleur", photos, undistort_options=opt)
    (scene / "sparse_txt").mkdir()
    pycolmap.Reconstruction(scene / "sparse").write_text(scene / "sparse_txt")
    n = m.num_reg_images()
    info = {"photos_placees": n, "photos_total": total, "pourcentage": 100 * n / total, "modeles": len(modeles),
            "points_3d": m.num_points3D(), "erreur_reprojection_px": m.compute_mean_reprojection_error()}
    save_json(scene / "colmap.json", info)
    print(info)
    print("DECISION :", "on continue." if n >= .9 * total else "moins de 90 % des photos placees, refaire des photos.")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--photos", default="data/photos")
    a.add_argument("--scene", default="data/scene")
    a = a.parse_args()
    main(ROOT / a.photos, ROOT / a.scene)
