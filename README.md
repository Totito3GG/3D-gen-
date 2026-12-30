# Projet 6 : Génération et reconstruction 3D

Génération de formes 3D simples (nuages de points) et reconstruction d'un objet réel photographié au smartphone avec Gaussian Splatting.

## Équipe

| Membre | Rôle | GitHub |
|---|---|---|
| À compléter | Partie A : génération 3D | @ |
| À compléter | Partie B : reconstruction et compression | @ |
| À compléter | Dépôt, démo, rapport et soutenance | @ |

## Objectifs

- **Partie A** : générer des chaises, tables et canapés (ModelNet10, 1 024 points) avec un VAE conditionnel.
- **Partie B** : reconstruire un objet à partir de 50 à 100 photos, puis réduire la taille du modèle et mesurer la vitesse.

## Installation

```bash
pip install -r requirements.txt
```

Les notebooks sont prévus pour Google Colab ou Kaggle, avec 12 Go de VRAM maximum.

## Lancement

À compléter : ordre des notebooks et commande de la démo.

| Notebook | Contenu |
|---|---|
| `01_donnees` | Préparation de ModelNet10 et des photos |
| `02_baseline` | Méthode simple de comparaison |
| `03_modele_vae` | Partie A : entraînement et génération |
| `04_gaussian_splatting` | Partie B : COLMAP, entraînement, compression |
| `05_evaluation` | Mesures et figures |
| `06_demo` | Démonstration |

## Résultats

À remplir uniquement avec des valeurs mesurées.

### Partie A

| Méthode | Chamfer (reconstruction) | Couverture | Diversité | VRAM max |
|---|---|---|---|---|
| Baseline | | | | |
| VAE conditionnel | | | | |

### Partie B

| Version | PSNR | SSIM | LPIPS | FPS | Taille (Mo) |
|---|---|---|---|---|---|
| Modèle original | | | | | |
| Modèle compressé | | | | | |

GPU utilisé pour les mesures : à compléter.
