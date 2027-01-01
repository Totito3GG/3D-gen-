"""Cree le generateur de la page de demo a partir du VAE entraine (CPU suffisant).

python -m src.formes_web [chemin/vae.pt]     par defaut : checkpoints/vae.pt

Ecrit demo/vae.js (le decodeur, execute ensuite par la page), demo/formes_3d.html et results/partie_a/interpolation.png.
L'interpolation est celle du cours : z = alpha * z1 + (1 - alpha) * z2.
"""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
CLASSES, N, LATENT, ECHELLE = ["Chaise", "Table", "Canapé"], 1024, 128, 20000


class VAE(nn.Module):
    """Meme architecture que notebooks/03_modele_vae.ipynb."""

    def __init__(self):
        super().__init__()
        self.classe = nn.Embedding(3, 16)
        self.points = nn.Sequential(nn.Conv1d(3, 64, 1), nn.BatchNorm1d(64), nn.ReLU(), nn.Conv1d(64, 128, 1), nn.BatchNorm1d(128),
                                    nn.ReLU(), nn.Conv1d(128, 256, 1), nn.BatchNorm1d(256), nn.ReLU())
        self.mu, self.logvar = nn.Linear(272, LATENT), nn.Linear(272, LATENT)
        self.decodeur = nn.Sequential(nn.Linear(LATENT + 16, 512), nn.ReLU(), nn.Linear(512, 1024), nn.ReLU(), nn.Linear(1024, N * 3))

    @torch.no_grad()
    def decoder(self, z, c):
        y = torch.full((len(z),), c)
        return self.decodeur(torch.cat([z, self.classe(y)], 1)).view(-1, N, 3).numpy()


def b64(x, t):
    return base64.b64encode(np.ascontiguousarray(x).astype(t).tobytes()).decode()


def exporter(vae):
    """Poids du decodeur, en entiers 16 bits : la page refait le calcul en JavaScript."""
    couches = []
    for c in vae.decodeur:
        if isinstance(c, nn.Linear):
            w = c.weight.detach().numpy()
            echelle = float(np.abs(w).max()) / 32767
            couches.append({"e": w.shape[1], "s": w.shape[0], "echelle": echelle, "w": b64(np.round(w / echelle), "<i2"), "b": b64(c.bias.detach().numpy(), "<f4")})
    return {"n": N, "latent": LATENT, "classes": CLASSES, "classe": b64(vae.classe.weight.detach().numpy(), "<f4"), "couches": couches}


def figure(chemins, sortie, vues=6):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(12, 5.6))
    for i, (nom, x) in enumerate(chemins.items()):
        for j, k in enumerate(np.linspace(0, len(x) - 1, vues).round().astype(int)):
            ax, p = fig.add_subplot(3, vues, i * vues + j + 1, projection="3d"), x[k]
            ax.scatter(p[:, 0], p[:, 1], p[:, 2], s=3, c=p[:, 2], linewidths=0)
            ax.set(xlim=(-.62, .62), ylim=(-.62, .62), zlim=(-.62, .62))
            ax.set_box_aspect((1, 1, 1), zoom=1.45)
            ax.set_axis_off()
            if j in (0, vues - 1):
                ax.set_title(f"{nom} {'A' if j == 0 else 'B'}", fontsize=13, y=.93)
    fig.subplots_adjust(0, 0, 1, .96, 0, 0)
    fig.savefig(sortie, dpi=150)


def main():
    poids = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "checkpoints/vae.pt"
    if not poids.exists():
        raise SystemExit(f"Fichier absent : {poids}")
    vae = VAE()
    vae.load_state_dict(torch.load(poids, map_location="cpu", weights_only=True))
    vae.eval()
    torch.manual_seed(42)
    chemins = {}
    for c, nom in enumerate(CLASSES):
        z1, z2 = torch.randn(1, LATENT), torch.randn(1, LATENT)
        alpha = torch.linspace(1, 0, 25).view(-1, 1)
        chemins[nom] = vae.decoder(alpha * z1 + (1 - alpha) * z2, c)
    (ROOT / "demo/vae.js").write_text("window.VAE=" + json.dumps(exporter(vae), ensure_ascii=False) + ";", encoding="utf8")
    page = (ROOT / "demo/page/modele.html").read_text(encoding="utf8")
    meubles = page[page.index('<section class="meubles"'):page.index('<section class="ours"')]
    (ROOT / "demo/formes_3d.html").write_text(
        "<!doctype html>\n<html lang=\"fr\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>Générer un meuble</title><link rel=\"stylesheet\" href=\"page/style.css\"><style>.meubles{min-height:100vh}</style></head>"
        f"<body>{meubles}<script src=\"page/visionneuse.js\"></script><script>chargerModele(document.getElementById(\"meubles\"),\"vae.js\")</script></body></html>\n", encoding="utf8")
    figure(chemins, ROOT / "results/partie_a/interpolation.png")
    print("cree : demo/vae.js, demo/formes_3d.html, results/partie_a/interpolation.png")


if __name__ == "__main__":
    main()
