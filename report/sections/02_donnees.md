# 2. Données

## 2.1 ModelNet10

ModelNet10 est un jeu de modèles 3D d'objets, publié par l'université de Princeton [1]. Nous gardons trois classes : chaise, table et canapé. Le découpage officiel entre entraînement et test est conservé. Chaque objet est converti en 1 024 points tirés sur sa surface, puis centré et ramené dans une sphère de rayon 1.

Nous gardons au plus 550 objets par classe pour l'entraînement : 550 chaises, 392 tables et 550 canapés, soit 1 492 objets. Le test compte 100 objets par classe. Aucun fichier n'a été signalé illisible. Nous n'avons pas mis de côté de jeu de validation.

## 2.2 Nos photographies

L'objet photographié est {{e.objet}}. Il a été choisi parce qu'il est immobile, mat et riche en détails : les surfaces brillantes, transparentes ou unies trompent la recherche de points communs entre les images. Il est posé sur des feuilles imprimées, qui donnent à COLMAP des repères au sol. Les images ont été prises avec {{e.telephone}}. C'est le photographe qui tourne autour de l'objet.

Le jeu réunit {{c.colmap.par_source.photo}} photos (1 200 × 1 600 pixels) et {{c.colmap.par_source.video}} images tirées de deux courtes vidéos du même objet (464 × 832 pixels). Chaque vidéo est découpée en tranches de même durée et un script garde l'image la plus nette de chaque tranche. Les vidéos ont été compressées par la messagerie qui a servi à les transférer : elles sont donc moins détaillées que les photos.

Nous avions 18 photos au départ. Un premier entraînement montrait l'ours en double sur certaines vues. En comptant les points communs à chaque photo et aux vidéos, nous avons constaté que l'ours ou les feuilles avaient bougé entre les prises de vue pour 13 photos, ou qu'aucun point commun ne permettait de le vérifier. Nous les avons écartées sur ce critère, puis nous avons tout recalculé.

Après COLMAP, toutes les images sont recadrées et ramenées à une même caméra. Les fichiers utilisés ne contiennent pas de position GPS.

| Mesure | Valeur |
|---|---|
| Images fournies à COLMAP | {{c.colmap.photos_total}} |
| Images placées | {{c.colmap.photos_placees}} ({{c.colmap.pourcentage|.0f}} %) |
| Vues d'entraînement | {{c.vues_train}} |
| Vues de test | {{c.vues_test}} |
| Résolution des mesures | {{c.resolution}} pixels |

Tableau 1. Données de la partie B.

Une image sur huit est réservée au test. Ces images servent à estimer la position des caméras avec COLMAP, mais jamais à entraîner les gaussiennes.
