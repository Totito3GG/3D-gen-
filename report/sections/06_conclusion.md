# 6. Conclusion

Nous avons construit deux chaînes complètes, de la donnée à la démonstration interactive. La partie B montre que des photos et des vidéos de téléphone suffisent pour obtenir une scène 3D que l'on parcourt dans un navigateur, sans connexion. La compression divise la taille du fichier par {{b.compresse.gain_taille|.1f}}, avec un changement de PSNR de {{delta_psnr}} dB sur nos vues de test.

La partie A montre qu'un petit modèle crée des meubles reconnaissables, mais que ses formes restent moins précises que de vrais objets. La suite la plus utile serait de filmer un objet qui ne bouge pas entre les prises, en meilleure résolution, puis de refaire les mesures sur plusieurs objets.

**Contributions.** Personne 1 ({{e.personne_1}}) : partie A. Personne 2 ({{e.personne_2}}) : partie B. Personne 3 ({{e.personne_3}}) : dépôt, démo, rapport et soutenance. Dépôt : {{e.depot}}.

## Références

<div class="refs">

[1] Z. Wu et al., « 3D ShapeNets: A Deep Representation for Volumetric Shapes », CVPR, 2015.

[2] J. L. Schönberger et J.-M. Frahm, « Structure-from-Motion Revisited », CVPR, 2016.

[3] B. Kerbl et al., « 3D Gaussian Splatting for Real-Time Radiance Field Rendering », ACM Transactions on Graphics, 2023.

[4] gsplat, version 1.5.3, github.com/nerfstudio-project/gsplat.

[5] PlayCanvas, splat-transform, github.com/playcanvas/splat-transform.

[6] R. Zhang et al., « The Unreasonable Effectiveness of Deep Features as a Perceptual Metric » (LPIPS), CVPR, 2018.

</div>
