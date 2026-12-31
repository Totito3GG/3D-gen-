# Fiche des données

| Jeu | Usage | Format | Obtention |
|---|---|---|---|
| ModelNet10 | Résultats A : 1 492 objets d'entraînement, 300 de test | chair, table, sofa ; 1 024 points | site officiel, notebook 03 |
| Photos simulées | Essai B | 48 vues 640 × 480 | `python -m src.photos_essai` |
| Photos de l'équipe | Résultats finaux B | 60 à 80 JPG dans `photos_brutes/` | `docs/guide_prise_de_vue.md` |

Chaque forme est centrée et ramenée dans la sphère unité. Les découpages train/test de ModelNet10 sont conservés. Pour les photos, une vue sur huit est réservée au test.

Les données ne sont pas versionnées (voir `.gitignore`).
