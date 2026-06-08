# Méthode de scoring

Le scoring compare les prévisions météo normalisées aux observations réelles d'une journée civile mesurée par la station officielle de référence de la ville.

Les scores sont exprimés sur 100 :

- `100` : excellent ;
- `0` : non fiable sur le critère comparé ;
- `null` : score non calculable faute de donnée comparable.

## Horizons

Les scores sont calculés séparément pour les horizons :

- J-1 (`1`) ;
- J-3 (`3`) ;
- J-5 (`5`) ;
- J-7 (`7`) ;
- J-10 (`10`) ;
- J-15 (`15`).

Un score global sans horizon est uniquement une synthèse et ne doit pas masquer les écarts entre horizons.

## Couverture et confiance

Chaque score expose :

- `sample_count` : nombre de comparaisons réellement effectuées ;
- `coverage_rate` : proportion de critères/jours comparables ;
- `confidence` : `high`, `medium`, `low`.

Règles recommandées :

| Confiance | Condition |
| --- | --- |
| `high` | couverture >= 85% et au moins 30 comparaisons |
| `medium` | couverture >= 60% et au moins 10 comparaisons |
| `low` | sinon |

## Données manquantes

Une donnée manquante n'est pas une erreur de prévision. Elle est exclue du score du critère concerné et réduit la couverture.

Cas distingués :

- prévision absente ;
- observation absente ;
- station ne mesurant pas le critère ;
- source ne fournissant pas le critère ;
- donnée incohérente ;
- comparaison partielle.

## Score température

Variables comparées lorsque disponibles :

- température minimale ;
- température maximale ;
- température moyenne ;
- température ressentie.

Pour une erreur absolue en degrés Celsius `e` :

```text
temperature_component = max(0, 100 - 12.5 * e)
```

Ainsi :

- 0 °C d'écart = 100 ;
- 2 °C = 75 ;
- 4 °C = 50 ;
- 8 °C ou plus = 0.

Le score température est la moyenne des composantes disponibles. Min/max peuvent être pondérées davantage que moyenne/ressentie en V1 :

```text
temp_score = weighted_avg({
  temp_min: 0.35,
  temp_max: 0.35,
  temp_mean: 0.20,
  feels_like: 0.10
})
```

## Score pluie

Le score pluie combine :

1. occurrence pluie oui/non ;
2. quantité de pluie ;
3. probabilité de pluie si disponible.

### Occurrence

Une journée est considérée pluvieuse si la pluie observée est `>= 0.2 mm`.

```text
rain_event_score = 100 si occurrence prévue correcte, sinon 0
```

Pour éviter de surpénaliser les bruines, une erreur sur une pluie réelle inférieure à `1 mm` peut être plafonnée à une pénalité modérée.

### Quantité

Pour un écart absolu `e_mm` :

```text
rain_amount_score = max(0, 100 - 20 * sqrt(e_mm))
```

Cette formule pénalise fortement les erreurs visibles tout en gardant une progressivité.

### Catégories de pluie

- petite pluie : `0.2` à `< 2 mm` ;
- pluie modérée : `2` à `< 10 mm` ;
- forte pluie : `>= 10 mm`.

Le calcul conserve la catégorie pour expliquer les erreurs.

### Pondération pluie

```text
rain_score = 0.55 * event + 0.35 * amount + 0.10 * probability
```

Si la probabilité est absente, les poids restants sont renormalisés.

## Score vent

Variables :

- vitesse moyenne ;
- rafales ;
- direction si disponible.

```text
wind_speed_component = max(0, 100 - 5 * abs(delta_kmh))
gust_component = max(0, 100 - 3 * abs(delta_kmh))
direction_component = max(0, 100 - angular_delta_degrees / 1.8)
```

Pondération :

```text
wind_score = weighted_avg({ speed: 0.50, gust: 0.35, direction: 0.15 })
```

La direction n'est calculée que si les deux sources la fournissent.

## Score conditions générales

Les pictogrammes des sources sont normalisés vers des catégories communes :

- `sunny` ;
- `partly_cloudy` ;
- `cloudy` ;
- `fog` ;
- `rain` ;
- `storm` ;
- `snow` ;
- `mixed` ;
- `unknown`.

Matrice simple V1 :

- même catégorie : 100 ;
- catégorie voisine acceptable : 65 ;
- catégorie météo proche mais imprécise : 35 ;
- contradiction forte : 0.

Exemples :

- `partly_cloudy` vs `cloudy` : 65 ;
- `rain` vs `storm` : 65 ;
- `sunny` vs `rain` : 0.

## Scores enrichis

Humidité, pression, visibilité, UV et couverture nuageuse sont calculés uniquement si la source et la station les fournissent. Ils enrichissent les fiches détaillées mais ont un poids faible dans le global V1.

## Score global

Pondération recommandée :

```text
global_score = weighted_avg({
  temperature: 0.35,
  rain: 0.35,
  wind: 0.15,
  conditions: 0.15
})
```

Les critères indisponibles sont exclus et les poids restants sont renormalisés. Le front doit signaler le nombre de critères ayant réellement contribué.

## Transparence affichée

Pour chaque classement, l'utilisateur doit voir :

- la période ;
- le nombre de comparaisons ;
- la couverture ;
- la station officielle utilisée ;
- les avertissements station ;
- les critères exclus ;
- les limites spécifiques, notamment pluie locale et pictogrammes subjectifs.
