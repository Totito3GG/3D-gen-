"""Produit tous les livrables de la partie B a partir d'un PLY entraine.

python -m src.livrer_b --config configs/gs_photos.json            (moteur interne, src.train_gs)
python -m src.livrer_b --config ... --ply X.ply --gsplat-exemples gsplat/examples --train-json train_step6999_rank0.json
Une configuration d'essai ecrit dans results/essai/ et demo/essai/, jamais a la place des vrais resultats.
"""
import argparse
import json
import platform
from pathlib import Path

import numpy as np
import torch

from . import partie_b as b
from .common import ROOT, device, outdir, save_json
from .scenes import load_scene
from .train_gs import views_of


def main(a):
    cfg = json.loads((ROOT / a.config).read_text(encoding="utf8"))
    dev, bg, moteur, essai = torch.device(device()), cfg["background"], cfg["backend"], "essai" in cfg["name"]
    if a.gsplat_exemples:
        train, test = b.vues_gsplat(ROOT / cfg["scene"], a.gsplat_exemples, dev)
        bg = 0.  # fond de simple_trainer.py
        journal = json.loads(Path(a.train_json).read_text())
        vram = journal["mem"]
    else:
        s = load_scene(cfg)
        train, test = (views_of(s, np.flatnonzero(m), dev) for m in (~s["test"], s["test"]))
        journal = json.loads((ROOT / "results" / cfg["name"] / "train.json").read_text())
        vram = journal.get("vram_max_Go", 0.)
    original = Path(a.ply or ROOT / "checkpoints" / f"{cfg['name']}.ply")
    travail = outdir("checkpoints", cfg["name"] + "_versions")
    sortie = outdir(*(["results", "essai"] if essai else ["results"]), "partie_b")
    demo = outdir(*(["demo", "essai"] if essai else ["demo"]))
    versions = b.compresser(original, travail)
    lignes, modeles = b.mesurer(versions, test, bg, moteur, vram, sortie, not a.sans_lpips)
    for l in lignes:
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in l.items()}, flush=True)
    b.figures(modeles, test, bg, moteur, sortie, "Photo simulée (test)" if essai else "Vraie photo (test)")
    b.figure_cameras(train, test, modeles["original"]["xyz"], sortie)
    v = test[0][0]
    save_json(sortie / "contexte.json", {
        "essai": essai, "moteur": "simple_trainer (gsplat 1.5.3)" if a.gsplat_exemples else f"interne ({moteur})",
        "machine": torch.cuda.get_device_name() if dev.type == "cuda" else f"CPU {platform.processor()}",
        "resolution": f"{v[3]} x {v[4]}", "vues_train": len(train), "vues_test": len(test),
        "etapes": a.etapes or cfg["steps"], "colmap": json.loads((ROOT / cfg["scene"] / "colmap.json").read_text())})
    ply, cible, modele = travail / "leger.ply", None, modeles["leger"]
    if cfg.get("demo_rayon"):  # la demo ne montre que l'objet et son support ; les mesures portent sur la scene entiere
        cible = b.isoler(ply, train, travail / "objet.ply", cfg["demo_rayon"])
        ply = travail / "objet.ply"
        modele = b.lire_ply(ply, dev)
    b.page_html(ply, train, demo / "scene_3d.html", travail, bg, cible)
    b.orbite(modele, train, bg, moteur, demo / "orbite.mp4", cible=cible, **({"taille": 384, "ips": 15} if essai else {}))
    print("Livrables :", sortie, demo)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/gs_photos.json")
    p.add_argument("--ply")
    p.add_argument("--gsplat-exemples")
    p.add_argument("--train-json")
    p.add_argument("--etapes", type=int)
    p.add_argument("--sans-lpips", action="store_true", help="laisse la colonne lpips vide (poids non telecharges)")
    main(p.parse_args())
