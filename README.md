# Projet 6 : génération et reconstruction 3D

- **Partie A** : générer des chaises, tables et canapés sous forme de nuages de points.
- **Partie B** : reconstruire un objet réel à partir de photos (COLMAP, Gaussian Splatting), puis réduire la taille du modèle.

> **État au 31 décembre** : la partie A est entraînée et mesurée. La partie B est entraînée et mesurée sur nos images. Il reste à livrer la page 3D des formes générées (`demo/formes_3d.html`).

## Équipe

| Rôle | GitHub | Travail |
|---|---|---|
| Personne 1 | @Totito3GG | Partie A : notebook 03 (données, baseline et VAE) |
| Personne 2 | @ayakhama3 | Partie B : notebooks 04a et 04b |
| Personne 3 | Ghita El Idrissi | Notebook 05, démo, documentation, rapport |

Un assistant d'IA (Claude) a aidé l'équipe pour le code et la rédaction.

## Installation (Windows, Python 3.10 ou plus, Node.js 22 ou plus)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
npm install --prefix outils @playcanvas/splat-transform
```

## Lancement

| Étape | Où | Commande ou notebook |
|---|---|---|
| Préparer ModelNet10, entraîner la baseline et le VAE, mesurer | Colab, GPU T4 | `notebooks/03_modele_vae.ipynb` |
| Figures de la partie A | PC | `python -m src.figures_partie_a` |
| Tirer des images d'une vidéo | PC | `python -m src.extraire_video VIDEO --sortie DOSSIER` |
| Contrôler les photos et trouver les caméras | PC | `notebooks/04a_colmap.ipynb` |
| Entraîner, compresser, mesurer | Kaggle, GPU | `notebooks/04b_gaussian_splatting.ipynb` |
| Tableaux et graphiques | PC | `notebooks/05_evaluation.ipynb` |
| Contrôler la livraison de la partie A | PC | `python -m src.verifier_partie_a` |
| Application : photos ou vidéo vers objet 3D, galerie et mesures | PC Windows, GPU récent | double-clic sur `Lancer.bat` |
| Générateur de meubles du site (demande `checkpoints/vae.pt`) | PC | `python -m src.formes_web` |
| Page de démo | PC | `python -m src.build_demo`, puis ouvrir `demo/index.html` |
| Rapport et diapositives en PDF | PC (Edge ou Chrome) | `python -m src.rapport` |
| Tests | PC | `python -m unittest discover tests` |

Le notebook 04a crée `projet6_kaggle.zip`, à déposer comme Dataset **privé** sur Kaggle. Le notebook 04b renvoie `livrables_b.zip`, à décompresser à la racine du projet.

Le rapport s'appelle `rapport_essai.pdf` tant qu'un vrai résultat ou un texte manque, puis `rapport_final.pdf`.

## Résultats

### Partie A (GPU T4, moyenne des trois classes)

| Méthode | Chamfer × 1000 (bas = mieux) | Couverture (haut = mieux) | MMD × 1000 (bas = mieux) | Diversité × 1000 |
|---|---|---|---|---|
| Baseline | 5,12 | 0,387 | 8,58 | 15,22 |
| VAE conditionnel | 5,80 | 0,407 | 7,94 | 12,72 |

VRAM maximale du notebook : 1,25 Go.

![Formes générées : baseline à gauche, VAE à droite](results/partie_a/formes_generees.png)

### Partie B

Un ours recouvert de roses en mousse : 95 images (5 photos, 90 images de vidéo), toutes placées par COLMAP. Entraînement avec gsplat 1.5.3 sur GPU T4, 7 000 étapes, 1,38 Go de VRAM. Mesures sur 12 vues jamais utilisées à l'entraînement.

| Version | PSNR (dB) | SSIM | LPIPS | Images/s | Taille (Mo) | Gaussiennes |
|---|---|---|---|---|---|---|
| Original | 26,09 | 0,910 | 0,110 | 113 | 215,5 | 913 192 |
| Élagué | 25,58 | 0,904 | 0,113 | 148 | 153,7 | 619 571 |
| Léger | 24,58 | 0,894 | 0,124 | 154 | 64,4 | 619 571 |
| Compressé | 24,56 | 0,894 | 0,125 | 169 | 8,4 | 619 571 |

![Deux vues de test : vraie image, modèle original, modèle compressé](results/partie_b/comparaison.png)

Les tableaux se trouvent dans `results/partie_a/metriques.csv` et `results/partie_b/metriques.csv`. Le rapport, les graphiques et les diapositives lisent ces deux fichiers.

## Organisation

| Dossier | Contenu |
|---|---|
| `notebooks/` | 03 : partie A ; 04a et 04b : partie B ; 05 : évaluation |
| `src/`, `configs/`, `tests/` | Code, réglages, tests |
| `data/` | Scripts et fiche des données (photos et scènes hors de Git) |
| `results/`, `demo/` | Résultats, démo hors ligne et vidéo de secours (`demo/orbite.mp4`) |
| `report/` | Textes (`sections/`), diapositives et PDF |
| `docs/` | Licences, éthique, fiche des modèles, guide de prise de vue |

Suivi : `TACHES.md`.
