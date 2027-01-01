"""Cree la page de demo : python -m src.build_demo

demo/index.html est rempli a partir de demo/page/modele.html ; les chiffres viennent des CSV et de contexte.json.
Si demo/vae.js existe (python -m src.formes_web), la page genere des meubles ; sinon, elle montre l'image du notebook 03.
"""
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOMS_A = {"baseline": "Baseline", "vae": "VAE"}
NOMS_B = {"original": "Original", "elague": "Élagué", "leger": "Léger", "compresse": "Compressé"}


def fr(v, d):
    return f"{float(v):,.{d}f}".replace(",", "\u202f").replace(".", ",")


def lire(chemin):
    with open(ROOT / chemin, encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def table_a(lignes):
    cols = [("chamfer_x1000", "Chamfer × 1000", "bas = mieux", 2, min), ("mmd_x1000", "MMD × 1000", "bas = mieux", 2, min),
            ("couverture", "Couverture", "haut = mieux", 3, max), ("diversite_x1000", "Diversité × 1000", "haut = varié", 2, max)]
    tete = "".join(f"<th scope='col'>{n}<small>{s}</small></th>" for _, n, s, _, _ in cols)
    corps = ""
    for r in lignes:
        cases = "".join(f"<td{' class=mieux' if float(r[c]) == m(float(x[c]) for x in lignes) else ''}>{fr(r[c], d)}</td>" for c, _, _, d, m in cols)
        corps += f"<tr><td>{NOMS_A.get(r['methode'], r['methode'])}</td>{cases}</tr>"
    return f"<table><thead><tr><th scope='col'>Méthode</th>{tete}</tr></thead><tbody>{corps}</tbody></table>"


def table_b(lignes):
    grand = max(float(r["taille_mo"]) for r in lignes)
    corps = "".join(
        f"<tr><td>{NOMS_B.get(r['version'], r['version'])}</td><td class='barre'><i style='width:{100 * float(r['taille_mo']) / grand:.1f}%'></i></td>"
        f"<td>{fr(r['taille_mo'], 1)} Mo</td><td>{fr(r['psnr'], 2)} dB</td><td>{fr(r['ssim'], 3)}</td><td>{fr(r['fps'], 0)}</td></tr>" for r in lignes)
    return ("<table><thead><tr><th scope='col'>Version</th><th class='barre' aria-hidden='true'></th><th scope='col'>Taille</th><th scope='col'>PSNR</th>"
            f"<th scope='col'>SSIM</th><th scope='col'>Images/s</th></tr></thead><tbody>{corps}</tbody></table>")


def main():
    b, e = lire("results/partie_b/metriques.csv"), json.loads((ROOT / "equipe.json").read_text(encoding="utf8"))
    c = json.loads((ROOT / "results/partie_b/contexte.json").read_text(encoding="utf8"))
    v = {r["version"]: r for r in b}
    o, z, k = v["original"], v["compresse"], c["colmap"]
    valeurs = {
        "depot": e["depot"], **{f"personne_{i}": e[f"personne_{i}"] for i in (1, 2, 3)},
        "images": k["photos_total"], "placees": k["photos_placees"], "photos": k["par_source"]["photo"], "videos": k["par_source"]["video"],
        "gaussiennes": fr(o["nb_gaussiennes"], 0), "taille_debut": fr(o["taille_mo"], 1), "taille_fin": fr(z["taille_mo"], 1),
        "perte": fr(float(o["psnr"]) - float(z["psnr"]), 1),
        "gain": fr(float(o["taille_mo"]) / float(z["taille_mo"]), 1), "vues_test": c["vues_test"],
        "psnr_fin": fr(z["psnr"], 1), "ssim_fin": fr(z["ssim"], 3), "gaussiennes_fin": fr(z["nb_gaussiennes"], 0)}
    page = (ROOT / "demo/page/modele.html").read_text(encoding="utf8")
    for nom, x in valeurs.items():
        page = page.replace("{{" + nom + "}}", html.escape(str(x)))
    page = page.replace("{{table_a}}", table_a(lire("results/partie_a/metriques.csv"))).replace("{{table_b}}", table_b(b))
    if "{{" in page:
        raise SystemExit("Valeur manquante dans modele.html : " + page[page.index("{{"):][:40])
    (ROOT / "demo/index.html").write_text(page, encoding="utf8")
    print("demo/index.html :", "generateur en direct" if (ROOT / "demo/vae.js").exists() else "image des formes (demo/vae.js pas encore cree)")


if __name__ == "__main__":
    main()
