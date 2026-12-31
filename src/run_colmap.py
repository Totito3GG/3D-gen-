"""Retrouve les cameras a partir des photos (pip install pycolmap, fonctionne sans GPU).

python -m src.run_colmap [--photos data/photos] [--scene data/scene]
<photos> peut contenir des sous-dossiers : un par appareil ou par mode (photo, video). Les images d'un dossier dont le nom
commence par "video" sont comparees a leurs voisines dans le temps, pour gagner du temps. Toutes les images sont ensuite
ramenees a une meme camera, car le reste du projet attend une seule taille.
Sortie : <scene>/images, <scene>/sparse (binaire, pour gsplat), <scene>/sparse_txt, <scene>/colmap.json
"""
import argparse
import shutil

import pycolmap
from PIL import Image

from .common import ROOT, save_json


def paires(noms):
    """Paires d'images a comparer : voisines dans une meme video, toutes les autres combinaisons utiles sinon."""
    video = [n for n in noms if n.startswith("video")]
    photo = [n for n in noms if n not in video]
    serie = [n.rsplit("_", 1)[0] for n in video]
    out = {(a, b) for i, a in enumerate(photo) for b in photo[i + 1:] + video[::2]}
    for i, a in enumerate(video):
        out |= {(a, video[j]) for j in range(i + 1, len(video)) if (serie[i] == serie[j] and j - i <= 6) or i % 4 == j % 4 == 0}
    return sorted(out)


def camera_commune(scene, cote=1000):
    """Recadre et redimensionne les images corrigees pour qu'elles partagent une seule camera ; noms sans sous-dossier."""
    r = pycolmap.Reconstruction(scene / "sparse")
    champ = [min(min(c.principal_point_x, c.width - c.principal_point_x) / c.focal_length_x for c in r.cameras.values()),
             min(min(c.principal_point_y, c.height - c.principal_point_y) / c.focal_length_y for c in r.cameras.values())]
    f = cote / 2 / max(champ)
    W, H = int(2 * f * champ[0]), int(2 * f * champ[1])
    sortie = scene / "images_communes"
    sortie.mkdir()
    for im in r.images.values():
        c = r.cameras[im.camera_id]
        sx, sy = f / c.focal_length_x, f / c.focal_length_y
        x0, y0 = c.principal_point_x - W / 2 / sx, c.principal_point_y - H / 2 / sy
        nom = im.name.replace("/", "_").rsplit(".", 1)[0] + ".jpg"
        with Image.open(scene / "images" / im.name) as a:
            a.convert("RGB").resize((W, H), Image.LANCZOS, box=(max(0, x0), max(0, y0), min(a.width, x0 + W / sx), min(a.height, y0 + H / sy))).save(sortie / nom, quality=96)
        for q in im.points2D:
            q.xy = [(q.xy[0] - x0) * sx, (q.xy[1] - y0) * sy]
        im.name = nom
    for c in r.cameras.values():
        c.model = pycolmap.CameraModelId.PINHOLE
        c.width, c.height, c.params = W, H, [f, f, W / 2, H / 2]
    r.write(scene / "sparse")
    shutil.rmtree(scene / "images")
    sortie.rename(scene / "images")


def main(photos, scene):
    noms = sorted(p.relative_to(photos).as_posix() for p in photos.rglob("*") if p.is_file()) if photos.exists() else []
    total, dossiers = len(noms), {n.rpartition("/")[0] for n in noms}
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
    mode = pycolmap.CameraMode.PER_FOLDER if len(dossiers) > 1 else pycolmap.CameraMode.SINGLE
    if any(n.startswith("video") for n in noms):
        o = pycolmap.FeatureExtractionOptions()
        o.sift.max_num_features = 3000
        pycolmap.extract_features(base, photos, camera_mode=mode, extraction_options=o)
        (work / "paires.txt").write_text("\n".join(" ".join(p) for p in paires(noms)))
        q = pycolmap.ImportedPairingOptions()
        q.match_list_path = str(work / "paires.txt")
        pycolmap.match_image_pairs(base, pairing_options=q)
    else:
        pycolmap.extract_features(base, photos, camera_mode=mode)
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
    if len(dossiers) > 1:
        camera_commune(scene)
    (scene / "sparse_txt").mkdir()
    pycolmap.Reconstruction(scene / "sparse").write_text(scene / "sparse_txt")
    n = m.num_reg_images()
    info = {"photos_placees": n, "photos_total": total, "par_source": {d or "photos": sum(n.rpartition("/")[0] == d for n in noms) for d in sorted(dossiers)}, "pourcentage": 100 * n / total, "modeles": len(modeles),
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
