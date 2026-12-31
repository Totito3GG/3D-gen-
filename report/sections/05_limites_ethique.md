# 5. Limites, licences et éthique

## 5.1 Limites

- **Un seul objet.** Les mesures de la partie B portent sur une scène et {{c.vues_test}} vues de test. Elles ne permettent pas de conclure pour tous les objets.
- **Images modestes.** La plupart viennent de vidéos compressées, et certaines zones de l'objet sont moins filmées que d'autres.
- **Vues proches.** Les vues de test se trouvent sur les mêmes trajets que les vues d'entraînement, parfois à une fraction de seconde d'elles : les scores sont donc optimistes. Loin de ces trajets, par exemple sous l'objet, la qualité est inconnue et probablement plus faible.
- **Pas de surface.** Les gaussiennes donnent de belles images, mais pas un maillage propre à imprimer ou à mesurer.
- **Vitesse relative.** Les images par seconde dépendent de la machine et de la résolution. Seule la comparaison entre nos versions a un sens.
- **Peu de classes.** Le générateur de la partie A ne connaît que trois types de meubles.

## 5.2 Licences

Les outils utilisés sont libres : COLMAP (BSD 3 clauses), gsplat (Apache 2.0) et splat-transform (MIT). La page officielle de ModelNet n'affiche pas de licence explicite. Nous utilisons donc ces données seulement pour ce travail d'étude, sans les redistribuer. Les liens figurent dans le fichier `docs/licences.md` du dépôt.

## 5.3 Éthique

- **Droits sur l'objet.** Une reconstruction est une copie. Reproduire une œuvre protégée ou un lieu privé peut demander une autorisation. L'ours photographié appartient à un membre de l'équipe.
- **Vie privée.** Une scène 3D montre aussi l'arrière-plan. La pièce photographiée est privée : la démo ne garde donc que l'objet et son support, et les photos ne sont pas publiées dans le dépôt. Aucun visage, document personnel ou adresse n'apparaît dans nos figures.
- **Images trompeuses.** Une vue calculée peut passer pour une photographie. Nous signalons donc toujours les images de synthèse, et les zones non photographiées ne doivent pas servir de preuve.
- **Énergie.** Nous limitons les entraînements longs : un essai court valide la chaîne avant l'entraînement final.
