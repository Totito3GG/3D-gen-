# 3. Partie A : générer des formes 3D

## 3.1 Méthode

Chaque objet est un nuage de 1 024 points. Le modèle est un **auto-encodeur variationnel conditionnel** (VAE). L'encodeur applique les mêmes couches à chaque point (3 → 64 → 128 → 256), puis garde le maximum sur tous les points : le résultat ne dépend donc pas de leur ordre. Il produit la moyenne et la variance d'un vecteur latent de 128 valeurs. Le décodeur, trois couches denses, transforme ce vecteur en 1 024 points. La classe demandée est donnée à l'encodeur et au décodeur sous forme d'un petit vecteur appris.

La perte additionne deux termes. La **distance de Chamfer** compare deux nuages : pour chaque point, on cherche le plus proche dans l'autre nuage. Le **terme KL** rapproche l'espace latent de N(0, I), où l'on tire ensuite z pour générer. Son poids β, comme dans un β-VAE, monte jusqu'à 0,0001. Le tirage reste dérivable grâce à la *reparameterization trick* : z = μ + σε, avec ε tiré dans N(0, I).

La **baseline** est le même réseau, sans terme KL. Pour générer, on calcule la moyenne et la covariance des vecteurs latents de chaque classe, puis on tire dans cette gaussienne. Les deux modèles sont entraînés 200 époques, par lots de 32, avec Adam (pas de 0,001) et la graine 42, sur un GPU T4.

![Figure 1. Courbes d'entraînement. Le KL de la baseline est seulement mesuré, il n'entre pas dans sa perte.]({{dir_a}}/courbes_entrainement.png)

## 3.2 Résultats

{{table_a}}

Tableau 2. Moyenne des trois classes sur les objets de test. Chamfer et MMD : bas = mieux ; couverture : haut = mieux. La VRAM est le maximum atteint par l'ensemble du notebook, commun aux deux méthodes.

![Figure 2. Comparaison des méthodes de la partie A.]({{fig_a}})

La baseline **reconstruit** mieux les objets de test : sans terme KL, elle consacre toute sa capacité à la copie. Le VAE obtient de meilleures mesures de **génération** : ses formes sont en moyenne plus proches des vrais objets (MMD) et en couvrent un peu plus. L'écart de couverture reste faible, environ 2 points, et repose sur un seul entraînement par méthode : il ne suffit pas pour conclure à une vraie supériorité. Les formes du VAE sont aussi moins variées que celles de la baseline.

![Figure 3. Formes générées : baseline à gauche, VAE à droite.]({{dir_a}}/formes_generees.png)

## 3.3 Échecs

![Figure 4. Trois formes mal générées par le VAE, choisies à l'œil.]({{dir_a}}/echecs.png)

- **Chaise.** Les pieds sont dispersés. Ils représentent peu de points, donc pèsent peu dans la distance de Chamfer.
- **Table.** Presque tous les points vont au plateau. Il n'en reste que quelques-uns pour les pieds.
- **Canapé.** L'assise et le dossier se mélangent. Une explication probable est que le modèle fait la moyenne de plusieurs styles proches.
