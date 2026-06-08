# Plan pour le benchmark météo React TypeScript / Python

## 1. Objectif du projet

Créer une application qui compare la fiabilité des principaux sites et applications météo utilisés en France.

Le système devra récupérer leurs prévisions plusieurs jours à l’avance, puis les comparer à la météo réellement observée le jour concerné.

Les horizons de comparaison seront :

- 15 jours avant ;
- 10 jours avant ;
- 7 jours avant ;
- 5 jours avant ;
- 3 jours avant ;
- 1 jour avant.

L’objectif est de répondre à une question simple :

> Quel site météo est le plus fiable selon la ville, le type de météo et le délai de prévision ?

---

## 2. Stack retenue

La stack recommandée est :

- **React TypeScript** pour l’interface utilisateur ;
- **Python** pour le backend, la collecte, le scraping, la normalisation des données et les calculs ;
- **PostgreSQL** pour stocker l’historique des prévisions, les observations réelles et les scores ;
- un système de tâches planifiées pour collecter automatiquement les données chaque jour ;
- un système de graphiques côté front pour afficher les comparaisons.

Cette stack est cohérente parce que le cœur du projet repose sur la donnée, la récupération d’informations, l’analyse et le calcul d’écarts. Python est très adapté à cette partie.

---

## 3. Principe général du benchmark

Pour chaque ville suivie :

1. Le système récupère les prévisions des différents sites météo.
2. Chaque prévision est enregistrée avec son horizon : J-15, J-10, J-7, J-5, J-3 ou J-1.
3. Une fois la journée passée, le système récupère la météo réellement observée.
4. Les prévisions sont comparées avec cette météo réelle.
5. Des écarts sont calculés pour chaque site.
6. Un score est attribué selon la précision des prévisions.
7. Le front affiche les résultats sous forme de classements, graphiques et tableaux.

```mermaid
flowchart TD
    A[Sites météo comparés] --> B[Collecte des prévisions]
    B --> C[Stockage des prévisions par horizon]
    D[Station météo officielle la plus proche] --> E[Observation réelle du jour]
    E --> F[Comparaison prévision vs réalité]
    C --> F
    F --> G[Scores et classements]
    G --> H[Interface React TypeScript]
```

---

## 4. Source de vérité pour la météo réelle

La météo réelle devra être définie à partir de la **station météo officielle la plus proche** de chaque ville.

Cette station servira de référence fixe pour comparer les prévisions.

Pour chaque ville, il faudra donc associer :

- une station météo officielle de référence ;
- sa distance par rapport à la ville ;
- son altitude ;
- son niveau de fiabilité ;
- les types de données qu’elle fournit réellement.

Cette approche est simple, claire et défendable. Elle permet d’expliquer facilement aux utilisateurs d’où viennent les données réelles utilisées pour le benchmark.

---

## 5. Définition de la journée réelle

La journée réelle sera une **journée civile**, donc de minuit à 23h59, heure française.

Cela rend le benchmark plus compréhensible pour l’utilisateur.

La météo réelle du jour devra être calculée ou récupérée après la fin de la journée, idéalement le lendemain, afin d’avoir des données complètes.

Exemple :

- les prévisions pour le 20 juin sont collectées à J-15, J-10, J-7, J-5, J-3 et J-1 ;
- le 21 juin, le système récupère les observations réelles du 20 juin ;
- le système compare ensuite toutes les prévisions du 20 juin avec la réalité observée.

---

## 6. Données météo à comparer

Comme tu veux un benchmark météo complet, le système devra comparer plusieurs familles de données.

### Température

À comparer :

- température minimale prévue ;
- température maximale prévue ;
- température moyenne si disponible ;
- température ressentie si disponible.

La température est un critère central, généralement fiable à comparer.

### Pluie

À comparer :

- pluie annoncée ou non ;
- quantité de pluie prévue ;
- quantité de pluie réellement observée ;
- probabilité de pluie si les sites la fournissent.

La pluie est un critère important, mais plus difficile, car elle peut être très locale.

### Vent

À comparer :

- vitesse moyenne du vent ;
- rafales ;
- direction du vent si disponible.

Le vent peut être influencé par l’emplacement exact de la station, donc il faudra afficher les résultats avec prudence.

### Ciel et conditions générales

À comparer si possible :

- ensoleillé ;
- nuageux ;
- couvert ;
- brouillard ;
- pluie ;
- orage ;
- neige.

Ces données sont plus subjectives, car chaque site météo utilise ses propres pictogrammes. Elles devront être converties en catégories communes pour pouvoir être comparées proprement.

### Humidité, pression et autres données

À comparer si disponibles :

- humidité ;
- pression atmosphérique ;
- visibilité ;
- indice UV ;
- couverture nuageuse.

Ces critères peuvent enrichir le benchmark, mais tous les sites ne les fourniront pas forcément.

---

## 7. Gestion des données manquantes

Tous les sites météo ne fourniront pas les mêmes informations.

Le système devra donc distinguer :

- une prévision fausse ;
- une prévision absente ;
- une donnée réelle absente ;
- une donnée impossible à comparer.

Une source météo ne devra pas être pénalisée de la même manière pour une donnée absente que pour une donnée incorrecte.

Le front devra afficher clairement quand un score est basé sur moins de données qu’un autre.

---

## 8. Méthode de scoring

Le score devra être divisé en plusieurs catégories.

### Score température

Mesure l’écart entre les températures prévues et les températures observées.

Plus l’écart est faible, meilleur est le score.

### Score pluie

Mesure deux choses :

- est-ce que le site a correctement prévu qu’il allait pleuvoir ou non ;
- est-ce que la quantité de pluie prévue était proche de la quantité réelle.

Il faudra traiter séparément :

- les petites pluies ;
- les pluies modérées ;
- les fortes pluies.

Cela évite de donner le même poids à une erreur minime et à une erreur importante.

### Score vent

Mesure l’écart entre le vent prévu et le vent observé.

Le score pourra prendre en compte :

- la vitesse moyenne ;
- les rafales ;
- éventuellement la direction.

### Score conditions générales

Mesure si le résumé météo annoncé correspond à la réalité générale du jour.

Ce score sera moins précis que les scores numériques, mais utile pour l’expérience utilisateur.

### Score global

Le score global sera une synthèse des scores précédents.

Il devra être pondéré pour éviter qu’un seul critère domine tout le classement.

Par exemple, la température et la pluie peuvent avoir plus de poids que la pression ou l’humidité, car elles sont plus importantes pour l’utilisateur final.

---

## 9. Comparaison par horizon de prévision

Le benchmark devra permettre de voir la performance de chaque site selon le délai de prévision.

Un site pourra être :

- excellent à J-1 ;
- correct à J-3 ;
- faible à J-7 ;
- très approximatif à J-15.

Il faudra donc éviter un classement unique trop simpliste.

L’interface devra proposer des classements séparés par horizon :

- meilleur site à 1 jour ;
- meilleur site à 3 jours ;
- meilleur site à 5 jours ;
- meilleur site à 7 jours ;
- meilleur site à 10 jours ;
- meilleur site à 15 jours.

Un classement global pourra ensuite résumer les performances moyennes.

---

## 10. Comparaison par ville

La fiabilité météo dépend beaucoup de la zone géographique.

Le benchmark devra donc afficher les résultats :

- par ville ;
- par région ;
- au niveau national ;
- par type de climat si cela devient pertinent.

Cela permettra d’identifier des cas intéressants.

Par exemple :

- un site peut être très bon à Paris mais moins fiable sur la côte atlantique ;
- un autre peut mieux gérer la pluie dans le nord ;
- un autre peut être meilleur sur les températures dans le sud.

---

## 11. Sélection des villes

Pour une première version, il vaut mieux choisir un panel représentatif de villes françaises.

Il faudrait inclure :

- grandes villes ;
- villes côtières ;
- villes de montagne ;
- villes du nord ;
- villes du sud ;
- villes de l’ouest ;
- villes de l’est ;
- villes avec climats différents.

Cela donnera un benchmark plus crédible qu’une comparaison limitée à une ou deux villes.

---

## 12. Sélection des sites météo

Le benchmark devra comparer les sites ou applications météo les plus utilisés en France.

Il faudra vérifier pour chaque source :

- si les données sont accessibles légalement ;
- si une API existe ;
- si le scraping est autorisé ;
- si les données sont assez détaillées ;
- si les prévisions à 15 jours sont disponibles ;
- si les données peuvent être récupérées de manière stable.

Il faudra éviter de dépendre uniquement du scraping si une source officielle ou structurée est disponible.

Le scraping devra être utilisé avec prudence, car les sites peuvent changer leur structure et casser la collecte.

---

## 13. Fréquence de collecte

Le système devra collecter les prévisions tous les jours.

Pour chaque journée cible, il devra conserver les prévisions aux horizons choisis :

- J-15 ;
- J-10 ;
- J-7 ;
- J-5 ;
- J-3 ;
- J-1.

Il ne faut pas seulement garder la dernière prévision disponible. Il faut conserver l’historique complet, car c’est cet historique qui permet de savoir si un site était fiable longtemps à l’avance.

---

## 14. Vérification de la météo du jour

La vérification devra se faire après la journée concernée.

Le système devra :

1. identifier la ville concernée ;
2. retrouver sa station météo officielle de référence ;
3. récupérer les observations de la journée civile ;
4. vérifier que les données sont complètes ;
5. marquer les données comme validées ;
6. comparer les prévisions collectées avec ces observations ;
7. calculer les écarts ;
8. mettre à jour les scores.

Si la donnée réelle est incomplète, le système ne doit pas inventer une valeur. Il doit indiquer que la comparaison est indisponible ou partielle.

---

## 15. Gestion de la station la plus proche

La station la plus proche sera choisie comme source principale pour chaque ville.

Cependant, il faudra garder quelques règles de sécurité :

- si la station est trop éloignée, afficher un avertissement ;
- si la station a des données manquantes, ne pas calculer de score sur ces données ;
- si la station est trop différente en altitude, l’indiquer ;
- si la station ne mesure pas certains critères, exclure ces critères du score pour cette ville.

Cela permettra d’éviter des comparaisons injustes.

---

## 16. Interface utilisateur

L’interface devra être claire et orientée comparaison.

Elle devrait contenir :

- un classement général des sites météo ;
- un classement par horizon de prévision ;
- un classement par ville ;
- un classement par critère météo ;
- une fiche détaillée pour chaque site ;
- une fiche détaillée pour chaque ville ;
- des graphiques d’évolution ;
- des tableaux d’écarts ;
- une explication de la méthode de calcul.

L’utilisateur devra pouvoir comprendre rapidement :

- quel site est le plus fiable ;
- sur quel type de météo ;
- à quel horizon ;
- dans quelle ville ;
- avec quel niveau de confiance.

---

## 17. Transparence du benchmark

Le benchmark devra être transparent.

Il faudra afficher :

- la source de la météo réelle ;
- la station utilisée pour chaque ville ;
- la distance entre la ville et la station ;
- les données disponibles ;
- les données manquantes ;
- la méthode de calcul des scores ;
- les limites du système.

Cette transparence est importante pour rendre le benchmark crédible.

---

## 18. Limites à prendre en compte

Certaines limites devront être assumées dès le départ.

### La pluie est très locale

Une station peut ne pas détecter une averse tombée quelques kilomètres plus loin.

### Les pictogrammes sont subjectifs

Un site peut afficher “averses”, un autre “pluie faible”, un autre “nuageux avec pluie”. Il faudra harmoniser ces catégories.

### Les sources ne donnent pas toutes les mêmes données

Certaines sources seront plus détaillées que d’autres.

### La météo réelle dépend de la station choisie

La station la plus proche est un bon choix pour une V1, mais elle ne représente pas toujours parfaitement toute une ville.

### Les prévisions à 15 jours sont naturellement moins fiables

Il faudra éviter de juger les sites avec les mêmes attentes à J-15 et à J-1.

---

## 19. Découpage recommandé du projet

### Phase 1 — Cadrage

Définir :

- les villes suivies ;
- les stations de référence ;
- les sites météo comparés ;
- les critères météo mesurés ;
- les horizons de prévision ;
- la méthode de scoring.

### Phase 2 — Collecte des prévisions

Mettre en place la récupération quotidienne des prévisions pour chaque site et chaque ville.

Chaque prévision devra être conservée avec son horizon.

### Phase 3 — Collecte de la météo réelle

Mettre en place la récupération des observations officielles après chaque journée.

La donnée réelle devra provenir de la station officielle la plus proche.

### Phase 4 — Normalisation

Transformer toutes les données dans un format commun.

Cela permettra de comparer équitablement les différents sites météo.

### Phase 5 — Calcul des écarts

Comparer les prévisions avec les observations réelles.

Calculer les écarts pour chaque critère météo.

### Phase 6 — Scoring

Créer les scores par :

- site ;
- ville ;
- horizon ;
- critère météo ;
- période.

### Phase 7 — Interface de benchmark

Construire le front pour afficher :

- les classements ;
- les graphiques ;
- les détails ;
- les explications ;
- les limites de chaque comparaison.

### Phase 8 — Amélioration progressive

Ajouter progressivement :

- plus de villes ;
- plus de sites météo ;
- plus de critères ;
- des analyses régionales ;
- des scores plus avancés ;
- des alertes en cas de donnée incohérente.

---

## 20. Recommandation finale

La meilleure solution pour ton projet est :

- un front en **React TypeScript** ;
- un backend et système de collecte en **Python** ;
- une base de données historique ;
- une météo réelle basée sur la **station météo officielle la plus proche** ;
- une comparaison sur journée civile ;
- un benchmark par horizon : J-15, J-10, J-7, J-5, J-3 et J-1 ;
- des scores séparés par température, pluie, vent et conditions générales.

Le point le plus important sera de bien construire la source de vérité météo.  
Si cette partie est propre, le benchmark sera crédible, lisible et défendable.
