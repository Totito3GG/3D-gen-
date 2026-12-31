"""Lecture commune des resultats : le notebook 05, le rapport et les diapositives partent des memes CSV."""
import json

import pandas as pd

from .common import ROOT

NOMS = {"original": "Original", "elague": "Élagué", "leger": "Léger", "compresse": "Compressé"}


def dossier(partie):
    """(dossier, essai) : le vrai dossier s'il contient metriques.csv, sinon celui d'essai."""
    d = ROOT / "results" / partie
    return (d, False) if (d / "metriques.csv").exists() else (ROOT / "results/essai" / partie, True)


def lire(partie):
    d, essai = dossier(partie)
    t = pd.read_csv(d / "metriques.csv")
    if partie == "partie_a":  # distances affichees x1000, comme dans le notebook 03
        for c in ("chamfer", "mmd", "diversite"):
            if c in t:
                t[f"{c}_x1000"] = 1000 * t.pop(c)
    if partie == "partie_b":
        t["gain_taille"] = t["taille_mo"].iloc[0] / t["taille_mo"]
    return t, d, essai


def contexte_b():
    return json.loads((dossier("partie_b")[0] / "contexte.json").read_text(encoding="utf8"))
