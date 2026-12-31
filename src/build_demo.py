"""Partie 3 : demo/index.html reunit les pages des parties A et B (essai tant qu'une vraie page manque)."""
from .common import ROOT

IMAGES = {"formes_3d.html": "results/partie_a/formes_generees.png"}  # vraie image montree tant que la page 3D manque


def bloc(titre, fichier, texte):
    if not (ROOT / "demo" / fichier).exists() and (ROOT / IMAGES.get(fichier, "absent")).exists():
        return f"<section><h2>{titre}</h2><p>Images produites par le notebook 03.</p><img src='../{IMAGES[fichier]}' alt='{titre}'></section>"
    reel = (ROOT / "demo" / fichier).exists()
    src = fichier if reel else f"essai/{fichier}"
    if not (ROOT / "demo" / src).exists():
        return f"<section><h2>{titre}</h2><p class='essai'>Page pas encore livrée : demo/{fichier}</p></section>"
    note = "" if reel else "<p class='essai'>Fichier d'essai, à remplacer par le vrai résultat.</p>"
    return f"<section><h2>{titre}</h2><p>{texte}</p>{note}<iframe src='{src}' title='{titre}' allow='fullscreen'></iframe></section>"


def main():
    html = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Projet 6 : génération et reconstruction 3D</title>
<style>
body{{font:17px/1.5 system-ui,sans-serif;color:#1c2321;background:#f4f5f3;margin:0;padding:24px clamp(16px,3vw,48px) 48px}}
h1{{font-size:30px;line-height:1.2;margin:0 0 4px}}h2{{font-size:22px;margin:0 0 4px}}p{{margin:0 0 12px;max-width:70ch}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:32px;margin-top:24px}}
img{{width:100%}}
iframe{{width:100%;height:min(68vh,640px);border:1px solid #cfd5d1;border-radius:6px;background:#fff}}
.essai{{color:#8a3b00;font-weight:600}}
</style></head><body><h1>Génération et reconstruction 3D</h1>
<p>Deux façons d'obtenir de la 3D : inventer des formes à partir d'exemples, ou reproduire un objet à partir de photos.</p>
<main>{bloc("Formes générées", "formes_3d.html", "Choisir une forme, puis glisser pour la faire tourner.")}
{bloc("Objet reconstruit", "scene_3d.html", "Glisser pour tourner autour de l'objet, molette pour s'approcher.")}</main></body></html>"""
    (ROOT / "demo/index.html").write_text(html, encoding="utf8")
    print("demo/index.html :", *(f"{f} = {'reel' if (ROOT / 'demo' / f).exists() else 'pas encore livree'}" for f in ("formes_3d.html", "scene_3d.html")))


if __name__ == "__main__":
    main()
