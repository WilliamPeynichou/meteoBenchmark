# Modèle de données

Le modèle stocke l'historique complet des prévisions, les observations officielles, les écarts calculés et les agrégats de score. PostgreSQL est la base cible.

## Entités principales

### `weather_sources`

Sources météo comparées.

| Champ | Rôle |
| --- | --- |
| `id` | Identifiant technique |
| `code` | Code stable utilisé par API/front |
| `name` | Nom affiché |
| `source_type` | `official`, `commercial`, `media`, `aggregator`, `demo` |
| `access_mode` | API, open data, scraping autorisé, collecteur démo |
| `supports_horizons` | Horizons disponibles |
| `supported_metrics` | Critères fournis |
| `legal_notes` | Notes d'accès légal |
| `active` | Source activée |

### `weather_stations`

Stations officielles de référence.

| Champ | Rôle |
| --- | --- |
| `code` | Code station officiel |
| `network` | Réseau, par ex. Météo-France |
| `latitude`, `longitude`, `altitude_m` | Localisation |
| `reliability_level` | `high`, `medium`, `low` |
| `available_metrics` | Critères mesurés |
| `metadata` | Informations complémentaires |

### `cities`

Villes suivies.

Chaque ville référence une station officielle fixe via `reference_station_id`. Les champs `station_distance_km` et `station_altitude_delta_m` servent à afficher les limites de comparaison.

### `forecast_runs`

Un enregistrement par source, ville, date cible et horizon.

Champs clés :

- `source_id`, `city_id` ;
- `target_date` ;
- `horizon_days` ;
- `collected_at` ;
- `status` : collecte disponible, partielle, absente, erreur ;
- `raw_payload` : réponse brute conservée pour audit ;
- valeurs normalisées : température, pluie, vent, conditions, humidité, pression, UV, visibilité, nébulosité ;
- `missing_fields` : champs attendus absents.

Un index unique empêche de créer deux prévisions identiques pour `(source_id, city_id, target_date, horizon_days, collected_on)`.

### `daily_observations`

Observation réelle d'une journée civile pour une ville/station.

- `city_id`, `station_id`, `target_date` ;
- statut de complétude ;
- valeurs observées ;
- `available_fields`, `missing_fields` ;
- `raw_payload` ;
- `validated_at`.

### `forecast_comparisons`

Comparaison d'une prévision avec l'observation réelle correspondante.

- référence `forecast_run_id` et `observation_id` ;
- écarts numériques : températures, pluie, vent ;
- exactitudes : pluie oui/non, condition générale ;
- scores par critère ;
- score global ;
- couverture et statut métier.

### `score_aggregates`

Scores agrégés utilisés par les dashboards.

Dimensions possibles :

- source ;
- ville ;
- région ;
- horizon ;
- critère ;
- période.

Le champ `coverage_rate` indique la part des données comparables. `confidence` facilite l'affichage utilisateur.

### `collection_logs`

Journalise les jobs de collecte/scoring : date, source, ville, statut, erreurs éventuelles et durée.

## Contraintes métier

- `horizon_days` appartient à `{1, 3, 5, 7, 10, 15}`.
- Les valeurs météo numériques peuvent être nulles si absentes.
- Les champs nulls ne sont pas équivalents à une erreur : le statut métier explique pourquoi la donnée manque.
- Une observation incomplète ne doit pas générer de score sur les critères concernés.
- Les payloads bruts sont conservés pour audit, mais le front consomme principalement les valeurs normalisées.

## Données de seed V1

La première version suit un panel représentatif de villes françaises :

- Paris — grande ville / climat urbain océanique ;
- Lille — nord ;
- Brest — côte atlantique ;
- Nantes — ouest ;
- Bordeaux — sud-ouest ;
- Toulouse — sud-ouest intérieur ;
- Marseille — Méditerranée ;
- Nice — littoral méditerranéen ;
- Lyon — vallée / continentalisé ;
- Strasbourg — est continental ;
- Grenoble — montagne / vallée alpine ;
- Ajaccio — insulaire méditerranéen.

Les stations associées sont des références V1 plausibles à compléter avec les codes et métadonnées officielles réelles lors du branchement de collecteurs de production.
