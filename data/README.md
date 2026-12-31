# Fiche des données

| Jeu | Usage | Format | Obtention |
|---|---|---|---|
| ModelNet10 | Résultats A : 1 492 objets d'entraînement, 300 de test | chair, table, sofa ; 1 024 points | site officiel, notebook 03 |
| Photos simulées | Essai B | 48 vues 640 × 480 | `python -m src.photos_essai` |
| Images de l'équipe | Résultats finaux B | 18 photos (`photos/photo/`) et 90 images de vidéo (`photos/video/`) | `docs/guide_prise_de_vue.md`, `python -m src.extraire_video` |

Chaque forme est centrée et ramenée dans la sphère unité. Les découpages train/test de ModelNet10 sont conservés. Pour les images de l'équipe, une vue sur huit est réservée au test.

Les données ne sont pas versionnées (voir `.gitignore`).
