"""Figures de la partie A, tirees des sorties enregistrees dans notebooks/03_modele_vae.ipynb (aucun nouvel entrainement).

python -m src.figures_partie_a
"""
import base64
import io
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from .common import ROOT

ORANGE, BLEU = "#c2571a", "#1f6fb2"
# (image, colonne, titre) : echecs choisis a l'oeil parmi les formes affichees par le notebook
ECHECS = [(1, 3, "Chaise : pieds dispersés"), (3, 3, "Table : pieds presque vides"), (5, 0, "Canapé : assise et dossier mêlés")]


def sorties():
    """(texte d'entrainement, six images : baseline puis VAE, pour chaise, table et canape)."""
    nb = json.loads((ROOT / "notebooks/03_modele_vae.ipynb").read_text(encoding="utf8"))
    texte, images = "", []
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            t = "".join(o.get("text", ""))
            if "| KL =" in t:
                texte += t
            if "generer_baseline(c, 4)" in "".join(c["source"]) and "image/png" in o.get("data", {}):
                images.append(Image.open(io.BytesIO(base64.b64decode("".join(o["data"]["image/png"])))).convert("RGB"))
    if len(images) != 6:
        raise SystemExit(f"6 images attendues dans le notebook 03, {len(images)} trouvees")
    return texte, images


def courbes(texte):
    """Deux entrainements a la suite : la baseline, puis le VAE."""
    v = [(int(e), float(c), float(k)) for e, c, k in re.findall(r"poque (\d+) \| Chamfer x1000 = ([\d.]+) \| KL = ([\d.]+)", texte)]
    debuts = [i for i, x in enumerate(v) if x[0] == 1]
    if len(debuts) != 2:
        raise SystemExit("deux entrainements attendus dans le notebook 03")
    return v[:debuts[1]], v[debuts[1]:]


def main():
    d = ROOT / "results/partie_a"
    texte, images = sorties()

    l, h = images[0].size
    planche = Image.new("RGB", (2 * l, 3 * h), "white")
    for i, im in enumerate(images):
        planche.paste(im, (l * (i % 2), h * (i // 2)))
    planche.save(d / "formes_generees.png")

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.1))
    for run, nom, coul in zip(courbes(texte), ("Baseline (sans KL)", "VAE"), (ORANGE, BLEU)):
        e, c, k = zip(*run)
        axes[0].plot(e, c, color=coul, label=nom)
        axes[1].plot(e, k, color=coul, label=nom)
    axes[0].set(title="Chamfer × 1000 (entraînement)", xlabel="Époque", ylim=(0, None))
    axes[1].set(title="Terme KL", xlabel="Époque", ylim=(0, None))
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.25)
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(d / "courbes_entrainement.png", dpi=160)

    fig, axes = plt.subplots(1, 3, figsize=(8, 2.9))
    for ax, (i, j, titre) in zip(axes, ECHECS):
        ax.imshow(images[i].crop((j * l // 4, 24, (j + 1) * l // 4, h)))
        ax.set_title(titre, fontsize=10)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(d / "echecs.png", dpi=160)
    print("cree : formes_generees.png, courbes_entrainement.png, echecs.png")


if __name__ == "__main__":
    main()
