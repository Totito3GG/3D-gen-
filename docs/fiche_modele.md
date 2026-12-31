# Fiche des modèles

## Partie A : génération de formes
| | |
|---|---|
| Usage prévu | Générer des chaises, tables et canapés simples, dans un cadre d'enseignement |
| Usages exclus | Conception ou fabrication de meubles |
| Données | ModelNet10 : 550 chaises, 392 tables, 550 canapés ; test : 100 objets par classe |
| Modèle | VAE conditionnel sur 1 024 points, espace latent de 128 valeurs |
| Comparaison | Même auto-encodeur sans terme KL, puis tirage gaussien par classe |
| Réglages | `configs/vae.yaml`, graine 42, 200 époques |
| Résultats | `results/partie_a/metriques.csv` |

**Limites** : trois classes ; pieds et parties fines mal rendus ; un seul entraînement par méthode ; pas de jeu de validation séparé.

## Partie B : Gaussian Splatting

| | |
|---|---|
| Usage prévu | Visualiser un objet photographié, dans un cadre d'enseignement |
| Usages exclus | Mesure précise, impression 3D, preuve |
| Données | 95 images d'un seul objet (5 photos, 90 images de vidéo) ; une sur huit réservée au test |
| Moteur principal | `simple_trainer.py` de gsplat 1.5.3, 7 000 étapes |
| Moteur de secours | `src/train_gs.py` : même principe, densification simplifiée, couleur fixe |
| Réglages | `configs/gs_photos.json`, graine 42 |
| Résultats | `results/partie_b/metriques.csv` et `contexte.json` |

**Limites** : un seul objet ; qualité inconnue loin des trajets de prise de vue ; reflets et transparences mal rendus ; pas de maillage.
