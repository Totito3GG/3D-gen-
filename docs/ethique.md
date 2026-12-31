# Réflexion éthique

**Droits sur l'objet photographié.** Une reconstruction 3D est une copie. Pour une œuvre, une marque ou un objet qui ne nous appartient pas, il faut l'accord du propriétaire. *À compléter : objet, propriétaire, accord.*

**Vie privée.** La scène contient aussi l'arrière-plan. Avant l'entraînement, vérifier qu'aucun visage, document, écran ou adresse n'est visible. `src/check_photos.py` supprime les métadonnées, dont la position GPS. Les photos restent hors de GitHub, et le Dataset Kaggle doit rester privé.

**Images trompeuses.** Une vue calculée peut passer pour une vraie photo. Les figures indiquent donc toujours s'il s'agit d'une photo ou d'un rendu. Une zone jamais photographiée est inventée par le modèle et ne prouve rien.

**Biais.** ModelNet10 contient surtout des meubles de quelques styles. Les formes générées ne représentent pas la diversité réelle.

**Énergie.** Un essai court précède chaque entraînement long. *À compléter : durée GPU totale, lue dans les fichiers de résultats.*
