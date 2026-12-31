"""Partie 3 : assemble le rapport et les diapositives en PDF.

python -m src.rapport
Les chiffres viennent des CSV. Tant qu'un vrai resultat ou un texte [[a completer]] manque, le script ecrit
rapport_essai.pdf et diapositives_essai.pdf ; sinon rapport_final.pdf et diapositives.pdf.
"""
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import mistune
import pandas as pd

from . import evaluation, livrables
from .common import ROOT

NAVIGATEURS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               "google-chrome", "chromium"]
CSS_COMMUN = "*{box-sizing:border-box}mark{background:#ffe58a;padding:0 3px}table{border-collapse:collapse;font-variant-numeric:tabular-nums}" \
    "th,td{padding:4px 9px;border-bottom:1px solid #cdd4d0;text-align:left}th{border-bottom:1.5px solid #3a4440}img{max-width:100%}"
CSS_RAPPORT = CSS_COMMUN + """
@page{size:A4;margin:21mm 20mm 20mm;@bottom-right{content:counter(page) " / " counter(pages);font:9pt Calibri,sans-serif;color:#5b6762}
@bottom-left{content:"Projet 6 · Génération et reconstruction 3D";font:9pt Calibri,sans-serif;color:#5b6762}}
body{font:11pt/1.42 Calibri,Carlito,sans-serif;color:#1c2321;margin:0}
h1{font-size:17pt;margin:20pt 0 6pt;color:#14507f}h2{font-size:13pt;margin:13pt 0 4pt}h1,h2{break-after:avoid;line-height:1.2}
p{margin:0 0 7pt;orphans:3;widows:3}li{margin-bottom:3pt}ul,ol{margin:0 0 8pt;padding-left:18pt}
table{margin:4pt 0 4pt;font-size:10pt}table,figure{break-inside:avoid}figure{margin:8pt 0;text-align:center}figure img{max-height:70mm}figure img[src$='echecs.png'][src*='partie_b']{max-height:128mm}
figcaption,.leg{font-size:9.5pt;color:#4a5651;margin-bottom:9pt}.eq{text-align:center;font:italic 13pt Cambria,serif}
.tete{border-bottom:2px solid #14507f;margin-bottom:6pt;padding-bottom:8pt}.tete b{font-size:23pt;line-height:1.15;display:block;color:#14507f}
.refs{font-size:9.5pt}.refs p{margin-bottom:3pt}.essai{background:#fff1cf;border:1px solid #d9a400;padding:6pt 9pt;font-weight:600}"""
CSS_DIAPO = CSS_COMMUN + """
@page{size:338.67mm 190.5mm;margin:0}body{margin:0;font:29px/1.4 Calibri,Carlito,sans-serif;color:#1c2321}
section{width:338.67mm;height:190.4mm;padding:14mm 18mm 17mm;break-after:page;position:relative;display:flex;flex-direction:column;gap:6mm;overflow:hidden}
h1{font-size:60px;line-height:1.1;margin:0}h2{font-size:44px;line-height:1.15;margin:0;color:#14507f}h3{font-size:33px;margin:0 0 3mm}p,ul{margin:0}li{margin-bottom:3mm}
.titre{background:#14507f;color:#fff;justify-content:center}.titre mark{color:#1c2321}.noms{font-size:28px}
.deux{display:grid;grid-template-columns:1fr 1fr;gap:16mm;align-items:start;flex:1;min-height:0}.deux.large{grid-template-columns:1.15fr 1fr;gap:8mm;align-items:center}
section>img{flex:1;min-height:0;object-fit:contain;object-position:left center}table{font-size:21px}.vig{height:72mm;width:100%;object-fit:contain;object-position:left top;margin-top:5mm}td,th{padding:7px 8px}
.chiffres p{margin-bottom:6mm}.chiffres b{font-size:46px;color:#0b7a5b;display:block;line-height:1.1}.bas{border-top:1px solid #cdd4d0;padding-top:4mm}
.num{position:absolute;right:18mm;bottom:7mm;font-size:16px;color:#5b6762}.essai{position:absolute;left:18mm;bottom:7mm;font-size:16px;color:#8a3b00;font-weight:700}
.titre .num,.titre .essai{color:#fff}"""


def fr(v, fmt=""):
    if isinstance(v, float) and pd.isna(v):
        return "–"
    if fmt:
        return format(float(v), fmt).replace(".", ",").replace("-", "−")
    if isinstance(v, (int,)) or hasattr(v, "dtype") and v.dtype.kind == "i":
        return f"{int(v):,}".replace(",", "\u202f")
    return str(v)


def tableau(t, colonnes):
    lignes = "".join("<tr>" + "".join(f"<td>{fr(r[c], f)}</td>" for c, _, f in colonnes) + "</tr>" for _, r in t.iterrows())
    return "<table><thead><tr>" + "".join(f"<th>{n}</th>" for _, n, _ in colonnes) + f"</tr></thead><tbody>{lignes}</tbody></table>"


def contexte():
    figs = evaluation.main()
    a, da, ea = livrables.lire("partie_a")
    b, db, eb = livrables.lire("partie_b")
    e = json.loads((ROOT / "equipe.json").read_text(encoding="utf8"))
    v = b.set_index("version")
    o, z = v.loc["original"], v.loc["compresse"]
    t = b.assign(version=b["version"].map(livrables.NOMS), nb_gaussiennes=b["nb_gaussiennes"].astype(object))
    return {
        "essai": ea or eb, "noms": dict.fromkeys(e[f"personne_{i}"] or f"[[personne {i}]]" for i in (1, 2, 3)), "e": {k: x or f"[[{k.replace('_', ' ')}]]" for k, x in e.items()}, "c": livrables.contexte_b(),
        "b": {k: {c: (int(r[c]) if c == "nb_gaussiennes" else r[c]) for c in v.columns} for k, r in v.iterrows()},
        "table_a": tableau(a, [("methode", "Méthode", "")] + [("chamfer_x1000", "Chamfer × 1000", ".2f"), ("mmd_x1000", "MMD × 1000", ".2f"), ("couverture", "Couverture", ".3f"), ("diversite_x1000", "Diversité × 1000", ".2f")] + [("vram_go", "VRAM (Go)", ".2f")]),
        "table_b": tableau(t, [("version", "Version", ""), ("psnr", "PSNR (dB)", ".2f"), ("ssim", "SSIM", ".3f"), ("lpips", "LPIPS", ".3f"),
                               ("fps", "Images/s", ".0f"), ("taille_mo", "Taille (Mo)", ".2f"), ("nb_gaussiennes", "Gaussiennes", "")]),
        "retire": int(o["nb_gaussiennes"] - v.loc["elague", "nb_gaussiennes"]), "delta_psnr": fr(round(z["psnr"] - o["psnr"], 2) + 0., "+.2f") if abs(z["psnr"] - o["psnr"]) >= .005 else "moins de 0,01",
        "img_a": (fa if (fa := livrables.dossier("partie_a")[0] / "formes_generees.png").exists() else figs[1]).as_uri(),
        "fig_b": figs[0].as_uri(), "fig_a": figs[1].as_uri(), "dir_b": db.as_uri(), "dir_a": da.as_uri()}


def remplir(texte, ctx):
    def val(m):
        x = ctx
        for k in m[1].split("."):
            x = x[k]
        return fr(x, m[2] or "")
    texte = re.sub(r"\{\{([\w.]+)(?:\|([^}]+))?\}\}", val, texte)
    return re.sub(r"\[\[(.+?)\]\]", r"<mark>[\1]</mark>", texte, flags=re.S)


def en_pdf(corps, css, sortie):
    doc = f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><title>{html.escape(sortie.stem)}</title><style>{css}</style></head><body>{corps}</body></html>"
    nav = next((n for n in NAVIGATEURS if Path(n).exists() or shutil.which(n)), None)
    if not nav:
        raise SystemExit("Edge ou Chrome est necessaire pour creer le PDF.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        p, tmp = Path(d) / "doc.html", Path(d) / "doc.pdf"
        p.write_text(doc, encoding="utf8")
        subprocess.run([nav, "--headless=new", f"--user-data-dir={d}/profil", "--no-pdf-header-footer", "--allow-file-access-from-files",
                        f"--print-to-pdf={tmp}", p.as_uri()], check=True, capture_output=True, timeout=90)
        try:
            shutil.copyfile(tmp, sortie)
        except PermissionError:
            raise SystemExit(f"Fermer {sortie.name} dans le lecteur PDF, puis relancer.")
    print("cree :", sortie.relative_to(ROOT))


def main():
    ctx = contexte()
    ctx["equipe"] = " · ".join(ctx["noms"])  # une personne qui tient deux roles n'apparait qu'une fois
    md = mistune.create_markdown(escape=False, plugins=["table"])
    parties = []
    for f in sorted((ROOT / "report/sections").glob("*.md")):
        # les tableaux HTML doivent etre isoles par des lignes vides
        texte = remplir(f.read_text(encoding="utf8"), ctx)
        texte = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<figure><img src="\2"><figcaption>\1</figcaption></figure>', texte)
        parties.append(md(texte))
    corps = "\n".join(parties)
    corps = re.sub(r"<p>(Tableau \d)", r'<p class="leg">\1', corps)
    diapos = remplir((ROOT / "report/diapositives.html").read_text(encoding="utf8"), ctx)
    trous = len(re.findall("<mark>", corps)), len(re.findall("<mark>", diapos))
    essai = ctx["essai"] or any(trous)
    noms = " · ".join(remplir(n, ctx) for n in ctx["noms"])
    avis = "<p class='essai'>Version de travail : des résultats d'essai (images simulées) ou des textes à compléter sont encore présents.</p>" if essai else ""
    en_pdf(f"<div class='tete'><b>Génération et reconstruction 3D</b>Projet 6, IA générative visuelle · EMSI<br>{noms}<br>2 janvier 2027</div>{avis}{corps}",
           CSS_RAPPORT, ROOT / "report" / ("rapport_essai.pdf" if essai else "rapport_final.pdf"))
    n = iter(range(1, 100))
    marque = "<span class='essai'>Version d'essai</span>" if essai else ""
    diapos = re.sub("</section>", lambda _: f"{marque}<span class='num'>{next(n)}</span></section>", diapos)
    en_pdf(diapos, CSS_DIAPO, ROOT / "report" / ("diapositives_essai.pdf" if essai else "diapositives.pdf"))
    print(f"a completer : {trous[0]} passages dans le rapport, {trous[1]} dans les diapositives" + (" ; resultats d'essai utilises" if ctx["essai"] else ""))


if __name__ == "__main__":
    main()
