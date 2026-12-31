# Réflexion éthique

**Droits sur l'objet photographié.** Une reconstruction 3D est une copie. Pour une œuvre, une marque ou un objet qui ne nous appartient pas, il faut l'accord du propriétaire. Notre objet, un ours recouvert de roses en mousse, appartient à un membre de l'équipe.

**Vie privée.** La scène contient aussi l'arrière-plan. Avant l'entraînement, vérifier qu'aucun visage, document, écran ou adresse n'est visible. `src/check_photos.py` supprime les métadonnées, dont la position GPS. La démo ne montre que l'objet et son support. Les photos restent hors de GitHub, et le Dataset Kaggle doit rester privé.

**Images trompeuses.** Une vue calculée peut passer pour une vraie photo. Les figures indiquent donc toujours s'il s'agit d'une photo ou d'un rendu. Une zone jamais photographiée est inventée par le modèle et ne prouve rien.

**Biais.** ModelNet10 contient surtout des meubles de quelques styles. Les formes générées ne représentent pas la diversité réelle.

**Énergie.** Un essai court précède chaque entraînement long. Pour la partie B, l'entraînement final a duré environ 10 minutes sur un GPU T4 ; un premier entraînement complet, de même durée, a été écarté.
