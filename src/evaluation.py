"""Les deux graphiques du rapport, traces depuis les CSV."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from . import livrables
from .common import outdir

BLEU, ORANGE, ENCRE = "#1f6fb2", "#c2571a", "#3a4440"


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors=ENCRE, labelsize=9)


def main():
    a, _, ea = livrables.lire("partie_a")
    b, _, eb = livrables.lire("partie_b")
    sortie = outdir(*(["results", "essai"] if ea or eb else ["results"]), "evaluation")
    marque = {True: " (essai)", False: ""}

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(b["taille_mo"], b["psnr"], "-", color="#b9c2be", lw=1.5, zorder=1)
    ax.scatter(b["taille_mo"], b["psnr"], s=60, color=BLEU, zorder=2)
    # les versions superposees partagent une etiquette
    groupes, portee = [], b["taille_mo"].max() * .05
    for _, r in b.iterrows():
        g = next((g for g in groupes if abs(g[0] - r["taille_mo"]) < portee and abs(g[1] - r["psnr"]) < .15), None)
        if g:
            g[2].append(livrables.NOMS.get(r["version"], r["version"]))
        else:
            groupes.append((r["taille_mo"], r["psnr"], [livrables.NOMS.get(r["version"], r["version"])]))
    for x, y, noms in groupes:
        ax.annotate(", ".join(noms), (x, y), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9)
    m = b["psnr"].mean()
    ec = max(1., (b["psnr"].max() - b["psnr"].min()) * .8)  # au moins +/- 1 dB : ne pas grossir un ecart infime
    ax.set(xlabel="Taille du fichier (Mo)", ylabel="PSNR sur les photos de test (dB)", ylim=(min(m - ec, b["psnr"].min() - .2), max(m + ec, b["psnr"].max() + .4)),
           xlim=(0, b["taille_mo"].max() * 1.2), title="Partie B : qualité selon la taille" + marque[eb])
    ax.grid(alpha=.25)
    style(ax)
    fig.tight_layout()
    fig.savefig(sortie / "qualite_taille.png", dpi=160)

    mesures = [("chamfer_x1000", "Chamfer × 1000\n(bas = mieux)"), ("mmd_x1000", "MMD × 1000\n(bas = mieux)"), ("couverture", "Couverture\n(haut = mieux)"),
               ("diversite_x1000", "Diversité × 1000")]
    mesures = [m for m in mesures if a[m[0]].notna().any()]
    fig, axes = plt.subplots(1, len(mesures), figsize=(2.3 * len(mesures) + .6, 3.4))
    for ax, (c, t) in zip(axes, mesures):
        barres = ax.bar(a["methode"].str.replace("_", "\n"), a[c], color=[ORANGE, BLEU, "#6b7772", "#8c6bb1"][:len(a)], width=.6)
        ax.bar_label(barres, fmt="%.3g", fontsize=9, padding=2)
        ax.set_title(t, fontsize=10)
        ax.margins(y=.15)
        ax.set_yticks([])
        style(ax)
        ax.spines["left"].set_visible(False)
    fig.suptitle("Partie A : comparaison des méthodes" + marque[ea], fontsize=11)
    fig.tight_layout()
    fig.savefig(sortie / "comparaison_a.png", dpi=160)
    return [sortie / "qualite_taille.png", sortie / "comparaison_a.png"]


if __name__ == "__main__":
    print(*main())
