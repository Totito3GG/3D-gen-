# Répartition des tâches

Créer une issue GitHub par ligne et l'assigner à la personne indiquée.

## Personne 1 : Partie A, génération

- [x] A1. Préparer ModelNet10 : 3 classes, 2 000 objets maximum, 1 024 points (mardi soir)
- [x] A2. Baseline simple (mercredi)
- [x] A3. Premier entraînement du VAE conditionnel (mercredi)
- [ ] A4. Entraînement final, Chamfer, couverture, diversité, VRAM max (jeudi)
- [ ] A5. Rédiger la partie A du rapport (vendredi)

## Personne 2 : Partie B, reconstruction

- [x] B1. Tester la chaîne complète sur un jeu d'exemple (mardi soir)
- [ ] B2. Lancer COLMAP sur nos photos, vérifier qu'environ 90 % sont placées (mercredi)
- [ ] B3. Entraîner Gaussian Splatting, 1 photo sur 8 gardée pour le test (jeudi)
- [ ] B4. Compresser, puis mesurer PSNR, SSIM, LPIPS, FPS et taille (jeudi)
- [ ] B5. Rédiger la partie B du rapport (vendredi)

## Personne 3 : dépôt, démo, rapport

- [ ] C1. Créer le dépôt, inviter les membres, créer les issues (mardi soir)
- [x] C2. Rédiger introduction, données et méthode (mercredi)
- [ ] C3. Compléter `docs/` : licences, fiche du modèle, éthique (mercredi)
- [ ] C4. Figures et tableaux de résultats (jeudi)
- [ ] C5. Démo interactive et courte vidéo de secours (vendredi)
- [ ] C6. Assembler le rapport (6 à 8 pages) et les diapositives (vendredi)

## Tous ensemble

- [ ] T1. Prendre 50 à 100 photos de l'objet (mercredi matin)
- [ ] T2. Figer les résultats (jeudi soir)
- [ ] T3. Répéter la soutenance de 10 minutes, deux fois (vendredi)

## Ce qui reste (31 décembre)

- [ ] `demo/formes_3d.html` : page 3D des formes générées, utilisable sans Internet
- [ ] Relecture de la section 3 par la Personne 1 ; VRAM à mesurer séparément pour chaque méthode
- [ ] 60 à 80 photos dans `data/photos_brutes/` (`docs/guide_prise_de_vue.md`), puis notebooks 04a et 04b
- [ ] `equipe.json` et passages surlignés du rapport ; le PDF devient alors `rapport_final.pdf`
