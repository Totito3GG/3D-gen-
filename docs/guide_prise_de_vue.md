# Prise de vue de l'objet

**Objet** : immobile, mat, avec des motifs (poterie peinte, chaussure, livre illustré, plante artificielle). Éviter le verre, le métal poli, les objets unis et les personnes.

1. Poser l'objet sur un support **texturé** (journal, tissu à motifs) : COLMAP s'en sert pour situer l'appareil. Garder un arrière-plan simple.
2. Lumière douce et constante, sans flash.
3. Tourner autour de l'objet, sans jamais faire tourner l'objet lui-même.
4. Faire trois tours de 20 à 25 photos : à hauteur basse, moyenne et haute. Cela donne 60 à 75 photos.
5. Deux photos voisines doivent partager environ 70 % de leur contenu.
6. Même zoom, même orientation du téléphone, exposition et mise au point verrouillées, format JPG.
7. Copier les photos dans `data/photos_brutes/`, puis lancer `python -m src.check_photos`. Refaire les photos signalées comme floues.

Le script réduit les photos et retire leurs métadonnées, dont la position GPS.
