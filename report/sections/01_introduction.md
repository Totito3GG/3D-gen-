# 1. Introduction et objectifs

Une scène 3D peut s'obtenir de deux manières : on peut **inventer** une forme à partir d'exemples, ou **reproduire** un objet réel à partir de photographies. Ce projet explore les deux.

- **Partie A, génération.** Un petit modèle apprend à créer des chaises, des tables et des canapés sous forme de nuages de 1 024 points. On le compare à une méthode simple.
- **Partie B, reconstruction.** Des photos d'un objet ({{e.objet}}), prises au smartphone, sont transformées en une scène 3D que l'on peut parcourir. On réduit ensuite sa taille et on mesure la perte de qualité.

Nous nous sommes fixé trois contraintes : utiliser moins de 12 Go de mémoire GPU, pouvoir refaire chaque expérience à partir du dépôt, et mesurer chaque résultat sur des données jamais vues à l'entraînement.
