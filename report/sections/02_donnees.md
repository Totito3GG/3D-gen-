# 2. Données

## 2.1 ModelNet10

ModelNet10 est un jeu de modèles 3D d'objets, publié par l'université de Princeton [1]. Nous gardons trois classes : chaise, table et canapé. Le découpage officiel entre entraînement et test est conservé. Chaque objet est converti en 1 024 points tirés sur sa surface, puis centré et ramené dans une sphère de rayon 1.

Nous gardons au plus 550 objets par classe pour l'entraînement : 550 chaises, 392 tables et 550 canapés, soit 1 492 objets. Le test compte 100 objets par classe. Aucun fichier n'a été signalé illisible. Nous n'avons pas mis de côté de jeu de validation.

## 2.2 Nos photographies

L'objet photographié est {{e.objet}}. Il a été choisi parce qu'il est immobile, mat et riche en détails : les surfaces brillantes, transparentes ou unies trompent la recherche de points communs entre les images. Les photos ont été prises avec {{e.telephone}}, en trois tours, à hauteur basse, moyenne et haute. C'est le photographe qui tourne, jamais l'objet.

Un script contrôle ensuite chaque photo. Il compare la netteté et la luminosité à la médiane de la série, signale les images douteuses, réduit leur taille et supprime les métadonnées, dont la position GPS.

| Mesure | Valeur |
|---|---|
| Photos fournies à COLMAP | {{c.colmap.photos_total}} |
| Photos placées | {{c.colmap.photos_placees}} ({{c.colmap.pourcentage|.0f}} %) |
| Vues d'entraînement | {{c.vues_train}} |
| Vues de test | {{c.vues_test}} |
| Résolution des mesures | {{c.resolution}} pixels |

Tableau 1. Données de la partie B.

Une photo sur huit est réservée au test. Ces photos servent à estimer la position des caméras avec COLMAP, mais jamais à entraîner les gaussiennes.
