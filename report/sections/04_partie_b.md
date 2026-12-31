# 4. Partie B : reconstruire un objet réel

## 4.1 Retrouver les caméras

Pour reconstruire une scène, il faut savoir d'où chaque photo a été prise. COLMAP [2] le déduit des images seules. Il repère des points caractéristiques dans chaque photo, les associe d'une photo à l'autre, puis calcule en même temps la position des caméras et celle des points dans l'espace. Il produit aussi un nuage de points épars, qui sert de départ à l'étape suivante.

COLMAP a placé **{{c.colmap.photos_placees}} images sur {{c.colmap.photos_total}}**, avec une erreur de reprojection moyenne de {{c.colmap.erreur_reprojection_px|.2f}} pixel et {{c.colmap.points_3d}} points 3D. Notre seuil pour continuer était de 90 % d'images placées. La figure 5 montre les positions retrouvées.

![Figure 5. Positions des caméras retrouvées par COLMAP.]({{dir_b}}/cameras.png)

## 4.2 Gaussian Splatting

La scène est représentée par un grand nombre de gaussiennes 3D [3]. Chacune a une position, une taille selon trois axes, une orientation, une opacité et une couleur. Pour les scènes réelles, cette couleur peut varier selon l'angle de vue grâce aux harmoniques sphériques.

Pour afficher une vue, on projette chaque gaussienne sur l'image, où elle devient une tache elliptique. Les taches sont ensuite mélangées de l'avant vers l'arrière. La couleur d'un pixel vaut :

<p class="eq">C = Σ<sub>i</sub> c<sub>i</sub> α<sub>i</sub> Π<sub>j&lt;i</sub> (1 − α<sub>j</sub>)</p>

où c<sub>i</sub> est la couleur et α<sub>i</sub> l'opacité de la tache i en ce pixel. Ce calcul est dérivable : on compare l'image obtenue à la vraie photo et on corrige les gaussiennes par descente de gradient. La perte combine l'écart absolu moyen et la similarité structurelle (SSIM). Pendant l'entraînement, des gaussiennes sont ajoutées là où l'erreur persiste et les plus transparentes sont supprimées. L'entraînement et le rendu utilisent la bibliothèque gsplat [4].

| Réglage | Valeur |
|---|---|
| Moteur | {{c.moteur}} |
| Étapes | {{c.etapes}} |
| Machine | {{c.machine}} |
| Mémoire GPU maximale | {{b.original.vram_go|.2f}} Go |

Tableau 3. Conditions d'entraînement.

## 4.3 Réduire la taille du modèle

Nous comparons quatre versions du même modèle, produites avec l'outil splat-transform [5] :

1. **Original** : le modèle entraîné, en nombres à virgule sur 32 bits.
2. **Élagué** : sans les gaussiennes dont l'opacité est inférieure à 0,05.
3. **Léger** : l'élagué, avec des couleurs simplifiées (harmoniques sphériques de degré 1 au plus).
4. **Compressé** : le léger au format SOG, qui range les paramètres quantifiés dans des images.

## 4.4 Résultats

Les quatre versions sont mesurées par le même programme, sur les mêmes {{c.vues_test}} vues de test, à la même résolution et sur la même machine. La vitesse est une médiane sur neuf passages, en alternant les versions, pour qu'un ralentissement de la machine les touche toutes.

{{table_b}}

Tableau 4. Qualité, vitesse et taille des quatre versions. PSNR et SSIM : haut = mieux ; LPIPS [6] : bas = mieux.

![Figure 6. Qualité selon la taille du fichier.]({{fig_b}})

La version compressée est **{{b.compresse.gain_taille|.1f}} fois plus petite** que l'original. Son PSNR passe de {{b.original.psnr|.2f}} à {{b.compresse.psnr|.2f}} dB, et l'élagage a retiré {{retire}} gaussiennes sur {{b.original.nb_gaussiennes}}. La compression SOG réduit le fichier, pas le nombre de gaussiennes : on n'attend donc pas de gain de vitesse à cette étape. La figure 6 situe chaque version, et la figure 7 compare les images.

![Figure 7. Deux vues de test de qualité médiane.]({{dir_b}}/comparaison.png)

Le format SOG apporte la plus forte réduction : le fichier léger de {{b.leger.taille_mo|.1f}} Mo tombe à {{b.compresse.taille_mo|.1f}} Mo, presque sans perte de PSNR. C'est la simplification des couleurs qui coûte le plus en qualité, car le modèle rend moins bien les changements de teinte selon l'angle de vue. L'élagage retire environ un tiers des gaussiennes et accélère l'affichage. Sur la figure 7, les roses et les textes restent lisibles après compression, et les différences sont difficiles à voir à l'œil nu.

## 4.5 Échecs

La figure 8 montre les trois vues de test les moins bien rendues. La dernière colonne indique où se trouve l'erreur.

![Figure 8. Les trois moins bonnes vues de test.]({{dir_b}}/echecs.png)

La vue 1 est la moins bonne : l'ours est bien rendu, mais l'arrière-plan et le bord des feuilles, peu filmés sous cet angle, forment des taches. Dans les vues 4 et 5, l'erreur se concentre sur quelques feuilles, dont le texte est flou ou décalé, alors que l'ours est correct. L'explication la plus probable est qu'une feuille a légèrement glissé entre les deux vidéos.

La démo et la vidéo n'affichent que l'objet et son support, avec la version légère. Les mesures ci-dessus portent sur la scène entière.
