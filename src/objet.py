"""Un objet 3D a partir de photos ou d'une video, sur un PC : python -m src.objet IDENTIFIANT

Lance par app.py. Lit objets/<id>/bruts et ecrit, dans objets/<id> : etat.json (progression et mesures), vignette.jpg, scene.html.
Etapes : images nettes, cameras (COLMAP), gaussiennes (Brush, tout GPU recent), page 3D (splat-transform).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .common import ROOT

OBJETS = ROOT / "objets"
PHOTOS, VIDEOS = {".jpg", ".jpeg", ".png"}, {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
ETAPES = {"rapide": 2000, "normale": 7000}
MINIMUM = 20


class Arret(Exception):
    """Erreur a expliquer a l'utilisateur."""


def brush():
    for nom in ("brush_app.exe", "brush_app"):
        for p in sorted((ROOT / "outils").glob(f"brush*/**/{nom}")):
            return p
    return None


def ecrire(dossier, **champs):
    """Met etat.json a jour en une seule fois, pour que le serveur ne lise jamais un fichier a moitie ecrit."""
    f = dossier / "etat.json"
    e = json.loads(f.read_text(encoding="utf8")) if f.exists() else {}
    e.update(champs)
    tmp = dossier / "etat.tmp"
    tmp.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf8")
    for essai in range(20):  # Windows refuse le remplacement pendant une lecture
        try:
            os.replace(tmp, f)
            return e
        except PermissionError:
            time.sleep(.05)
    raise PermissionError(f)


def preparer(dossier, travail):
    """Photos controlees et images nettes de video, dans travail/photos."""
    from PIL import Image
    from . import check_photos, extraire_video
    bruts = sorted((dossier / "bruts").iterdir())
    photos, videos = [p for p in bruts if p.suffix.lower() in PHOTOS], [p for p in bruts if p.suffix.lower() in VIDEOS]
    lots = {}
    if photos:
        src, dst = travail / "src_photos", travail / "ok_photos"
        src.mkdir(), dst.mkdir()
        for p in photos:
            shutil.copy2(p, src / p.name)
        check_photos.main(src, dst, 1600)
        for p in sorted(dst.iterdir()):
            with Image.open(p) as im:
                lots.setdefault(f"photo{im.width}x{im.height}", []).append(p)
    for i, v in enumerate(videos, 1):
        brut, dst = travail / f"src_video{i}", travail / f"ok_video{i}"
        dst.mkdir()
        try:
            extraire_video.main(v, max(40, 80 // len(videos)), brut)
        except SystemExit as e:
            raise Arret(f"La vidéo {v.name} est trop courte. Filmez au moins 20 secondes en tournant autour de l'objet.") from e
        check_photos.main(brut, dst, 1600)
        lots[f"video{i}"] = sorted(dst.iterdir())
    total = sum(map(len, lots.values()))
    if total < MINIMUM:
        raise Arret(f"Il n'y a que {total} images. Il en faut au moins {MINIMUM}, et 50 ou plus pour un bon résultat.")
    sortie = travail / "photos"
    for nom, fichiers in lots.items():
        d = sortie / nom if len(lots) > 1 else sortie  # un dossier par appareil ou par sens, comme l'attend run_colmap
        d.mkdir(parents=True, exist_ok=True)
        for k, p in enumerate(fichiers):
            shutil.copy2(p, d / f"{nom}_{k:03d}.jpg")
    with Image.open(sorted(sortie.rglob("*.jpg"))[total // 2]) as im:
        im.thumbnail((900, 900))
        im.save(dossier / "vignette.jpg", quality=88)
    return sortie


def cameras(photos, travail):
    from . import run_colmap
    scene = travail / "scene"
    try:
        run_colmap.main(photos, scene)
    except SystemExit as e:
        raise Arret("COLMAP n'a pas retrouvé les caméras. Choisissez un objet mat et détaillé, posé sur un journal, et gardez beaucoup de recouvrement entre les photos.") from e
    info = json.loads((scene / "colmap.json").read_text(encoding="utf8"))
    if info["photos_placees"] < MINIMUM or info["pourcentage"] < 50:
        raise Arret(f"Seulement {info['photos_placees']} images placées sur {info['photos_total']}. Ajoutez des photos intermédiaires, sans flou, et recommencez.")
    jeu = travail / "jeu"  # Brush cherche images/ et sparse/0
    (jeu / "sparse/0").mkdir(parents=True)
    shutil.copytree(scene / "images", jeu / "images")
    for p in (scene / "sparse").glob("*.bin"):
        shutil.copy2(p, jeu / "sparse/0" / p.name)
    return scene, jeu, info


def entrainer(dossier, travail, jeu, etapes, suivre):
    """Gaussian Splatting avec Brush. Renvoie le PLY et les mesures sur les vues de test."""
    exe = brush()
    if not exe:
        raise Arret("Brush est absent. Fermez l'application et relancez Lancer.bat, qui l'installe.")
    cmd = [str(exe), str(jeu), "--total-steps", str(etapes), "--eval-split-every", "8", "--eval-every", str(etapes),
           "--export-every", str(etapes), "--export-path", str(travail), "--export-name", "original.ply", "--max-resolution", os.environ.get("PROJET6_RESOLUTION", "1000"),
           "--max-splats", "600000", "--sh-degree", "1", "--growth-stop-iter", str(int(etapes * .6)), "--seed", "42"]
    env = {**os.environ, "RUST_LOG": "brush_cli=info", "NO_COLOR": "1"}
    mesures, fin = {}, []
    with open(dossier / "brush.log", "w", encoding="utf8") as journal:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True, encoding="utf8", errors="replace")
        for l in p.stdout:
            journal.write(l)
            fin = (fin + [l])[-15:]
            if m := re.search(r"Refine iter (\d+), (\d+) splats", l):
                suivre(int(m[1]) / etapes, f"Étape {m[1]} sur {etapes}, " + f"{int(m[2]):,} gaussiennes.".replace(",", "\u202f"))
            if m := re.search(r"Eval iter \d+: PSNR ([\d.]+), ssim ([\d.]+)", l):
                mesures = {"psnr": round(float(m[1]), 2), "ssim": round(float(m[2]), 3)}
        code = p.wait()
    ply = travail / "original.ply"
    if code or not ply.exists():
        raise Arret("L'entraînement s'est arrêté. Mettez à jour le pilote de la carte graphique, fermez les jeux et réessayez. Détail dans brush.log : " + "".join(fin)[-300:].strip())
    return ply, mesures


def vues(scene):
    """Cameras au format de partie_b : ((R, t, K, W, H), None)."""
    import numpy as np
    import pycolmap
    import torch
    r, out = pycolmap.Reconstruction(scene / "sparse"), []
    for im in r.images.values():
        m, c = np.asarray(im.cam_from_world().matrix()), r.cameras[im.camera_id]
        out.append(((*(torch.tensor(np.array(x), dtype=torch.float32) for x in (m[:, :3], m[:, 3], c.calibration_matrix())), c.width, c.height), None))
    return out


def finir(dossier, travail, scene, ply):
    from .partie_b import isoler, lire_ply, page_html, transformer
    v = vues(scene)
    transformer(ply, "-N", "-V", "opacity,gt,0.05", "--ply-inria", travail / "elague.ply")
    centre = isoler(travail / "elague.ply", v, travail / "objet.ply", .62)
    n, tout = len(lire_ply(travail / "objet.ply")["xyz"]), len(lire_ply(travail / "elague.ply")["xyz"])
    choisi = travail / "objet.ply"
    if n < .05 * tout:  # l'objet n'est pas au centre : on garde toute la scene
        choisi, centre, n = travail / "elague.ply", None, tout
    transformer("-g", "cpu", choisi, travail / "objet.sog")
    page_html(choisi, v, dossier / "scene.html", travail, 0., centre)
    return {"nb_gaussiennes": n, "taille_mo": round((travail / "objet.sog").stat().st_size / 1e6, 1)}


def main(ident):
    dossier = OBJETS / ident
    etat = json.loads((dossier / "etat.json").read_text(encoding="utf8"))
    travail, t0 = dossier / "travail", time.time()
    if travail.exists():
        shutil.rmtree(travail)  # fichiers intermediaires d'un essai precedent, recrees ici
    travail.mkdir()
    def suivre(etape):
        return lambda p, d="": ecrire(dossier, etape=etape, progression=round(p, 3), detail=d)
    try:
        suivre(0)(0, "Tri des images.")
        photos = preparer(dossier, travail)
        suivre(1)(0, f"Comparaison de {sum(1 for _ in photos.rglob('*.jpg'))} images. C'est souvent long, surtout au-delà de 80 images.")
        scene, jeu, info = cameras(photos, travail)
        suivre(2)(0, f"{info['photos_placees']} images placées sur {info['photos_total']}. Démarrage de l'entraînement.")
        etapes = int(os.environ.get("PROJET6_ETAPES") or ETAPES.get(etat.get("qualite"), 7000))
        ply, mesures = entrainer(dossier, travail, jeu, etapes, suivre(2))
        suivre(3)(0, "Nettoyage et création de la page 3D.")
        mesures |= finir(dossier, travail, scene, ply)
        mesures |= {"images": info["photos_total"], "images_placees": info["photos_placees"], "etapes": etapes, "duree_s": round(time.time() - t0)}
        ecrire(dossier, etat="fini", etape=4, progression=1, detail="", mesures=mesures)
    except Arret as e:
        ecrire(dossier, etat="erreur", erreur=str(e))
        sys.exit(1)
    except Exception as e:
        ecrire(dossier, etat="erreur", erreur=f"Erreur inattendue ({type(e).__name__}). Le détail est dans objets/{ident}/journal.txt.")
        raise


if __name__ == "__main__":
    main(sys.argv[1])
