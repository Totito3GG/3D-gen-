"""Controle la livraison de la partie A avant l'assemblage : python -m src.verifier_partie_a"""
import json
import re
import sys

import pandas as pd

from .common import ROOT

COLONNES = ["methode", "chamfer", "couverture", "mmd", "diversite", "vram_go"]
COLONNES_X1000 = ["methode", "chamfer_x1000", "couverture", "mmd_x1000", "diversite_x1000", "vram_go"]


def controler(racine=ROOT):
    """Renvoie (erreurs, remarques). Une erreur empeche l'assemblage ; une remarque est a discuter."""
    err, rem = [], []
    fichiers = ["notebooks/03_modele_vae.ipynb", "configs/vae.yaml",
                "results/partie_a/metriques.csv", "results/partie_a/formes_generees.png", "results/partie_a/courbes_entrainement.png",
                "results/partie_a/echecs.png", "demo/formes_3d.html"]
    err += [f"absent : {f}" for f in fichiers if not (racine / f).exists()]

    rem += [f"{f} absent : son contenu est dans le notebook 03" for f in ("notebooks/01_donnees.ipynb", "notebooks/02_baseline.ipynb")
            if not (racine / f).exists()]

    p = racine / "results/partie_a/metriques.csv"
    if p.exists():
        t = pd.read_csv(p)
        if list(t.columns) not in (COLONNES, COLONNES_X1000):
            err.append(f"metriques.csv : colonnes {list(t.columns)}, attendu {COLONNES_X1000}")
        else:
            v = t[t.columns[1:]].apply(pd.to_numeric, errors="coerce")
            if v.isna().any().any():
                err.append("metriques.csv : valeurs manquantes ou non numeriques (utiliser le point decimal)")
            if len(t) < 2:
                err.append("metriques.csv : il faut au moins deux lignes, baseline et VAE")
            if not v["couverture"].dropna().between(0, 1).all():
                err.append("metriques.csv : la couverture doit etre une part entre 0 et 1, pas un pourcentage")
            if (v < 0).any().any():
                err.append("metriques.csv : valeurs negatives")
            if (v["vram_go"] > 12).any():
                rem.append("la VRAM depasse 12 Go")

    p = racine / "demo/formes_3d.html"
    if p.exists():
        h = p.read_text(encoding="utf8", errors="replace")
        if re.search(r"""<(script|link)[^>]+(src|href)\s*=\s*["']?(https?:)?//""", h):
            err.append("formes_3d.html charge un fichier sur Internet (Plotly : write_html(..., include_plotlyjs=True))")

    for p in (racine / "notebooks").glob("0[123]_*.ipynb"):
        cel = [c for c in json.loads(p.read_text(encoding="utf8"))["cells"] if c["cell_type"] == "code" and "".join(c["source"]).strip()]
        if any(o["output_type"] == "error" for c in cel for o in c["outputs"]):
            err.append(f"{p.name} contient une erreur d'execution")
        elif any(c["execution_count"] is None for c in cel):
            rem.append(f"{p.name} : des cellules n'ont pas ete executees")

    p = racine / "report/sections/03_partie_a.md"
    if not p.exists() or "[[" in p.read_text(encoding="utf8"):
        rem.append("section 3 du rapport pas encore redigee (report/sections/03_partie_a.md)")
    return err, rem


if __name__ == "__main__":
    err, rem = controler()
    print(*(f"ERREUR   {e}" for e in err), *(f"A VOIR   {r}" for r in rem), sep="\n")
    print("Partie A incomplete." if err else "Partie A prete a etre assemblee.")
    sys.exit(bool(err))
