# Contrat API — benchmark météo

Toutes les routes backend sont préfixées par `/api`. Les réponses sont en JSON et doivent rester compatibles avec le front React TypeScript.

## Principes

- Les scores sont toujours exposés avec `sampleCount`, `coverageRate` et `confidence`.
- Les données manquantes sont explicites via `availabilityStatus`, `missingFields` ou `warnings`.
- Les dates métier (`targetDate`, `periodStart`, `periodEnd`) sont au format ISO `YYYY-MM-DD`.
- Les horodatages techniques (`collectedAt`, `computedAt`) sont au format ISO datetime.
- Les horizons utilisent le nombre de jours avant la date cible : `15`, `10`, `7`, `5`, `3`, `1`.

## Santé

### `GET /api/health`

```json
{
  "status": "ok",
  "service": "weather-benchmark-api",
  "database": "ok",
  "version": "0.1.0"
}
```

## Référentiels

### `GET /api/cities`

Retourne les villes suivies avec leur station officielle de référence.

```json
[
  {
    "id": 1,
    "slug": "paris",
    "name": "Paris",
    "region": "Île-de-France",
    "climateType": "urban-oceanic",
    "latitude": 48.8566,
    "longitude": 2.3522,
    "altitudeM": 35,
    "referenceStation": {
      "id": 1,
      "code": "07156",
      "name": "Paris-Montsouris",
      "network": "Météo-France",
      "distanceKm": 4.3,
      "altitudeM": 75,
      "reliabilityLevel": "high",
      "availableMetrics": ["temperature", "rain", "wind", "humidity", "pressure", "conditions"],
      "warnings": []
    }
  }
]
```

### `GET /api/cities/{slug}`

Détail d'une ville, incluant les avertissements station, derniers scores et disponibilité des critères.

### `GET /api/sources`

```json
[
  {
    "id": 1,
    "code": "meteofrance",
    "name": "Météo-France",
    "type": "official",
    "accessMode": "api-or-open-data",
    "websiteUrl": "https://meteofrance.com",
    "supportsHorizons": [1, 3, 5, 7, 10, 15],
    "supportedMetrics": ["temperature", "rain", "wind", "conditions"],
    "active": true,
    "legalNotes": "Collecteur à brancher sur une source autorisée."
  }
]
```

### `GET /api/stations`

Liste les stations officielles disponibles et les villes associées.

### `GET /api/methodology`

Retourne le texte structuré de méthodologie : horizons, critères, pondérations, limites.

## Benchmark et scores

### `GET /api/benchmark/summary`

Vue consolidée pour le dashboard.

Paramètres optionnels :

- `citySlug`
- `sourceCode`
- `horizonDays`
- `criterion`
- `periodStart`
- `periodEnd`

```json
{
  "generatedAt": "2026-06-08T10:00:00Z",
  "period": { "start": "2026-05-01", "end": "2026-06-07" },
  "filters": { "citySlug": null, "horizonDays": null, "criterion": null },
  "overallRanking": [
    {
      "rank": 1,
      "sourceCode": "meteofrance",
      "sourceName": "Météo-France",
      "score": 86.4,
      "confidence": "high",
      "sampleCount": 420,
      "coverageRate": 0.93,
      "breakdown": {
        "temperature": 90.2,
        "rain": 81.5,
        "wind": 79.1,
        "conditions": 84.0
      }
    }
  ],
  "horizonRankings": [
    {
      "horizonDays": 3,
      "ranking": []
    }
  ],
  "cityHighlights": [],
  "stationWarnings": []
}
```

### `GET /api/rankings`

Retourne un classement agrégé.

Paramètres :

- `scope`: `national` | `region` | `city`
- `citySlug` si `scope=city`
- `region` si `scope=region`
- `horizonDays`
- `criterion`: `global` | `temperature` | `rain` | `wind` | `conditions` | `humidity` | `pressure`
- `periodStart`, `periodEnd`

### `GET /api/scores`

Retourne des agrégats de scores détaillés, groupables par `source`, `city`, `region`, `horizon`, `criterion`.

```json
[
  {
    "sourceCode": "weathernews",
    "citySlug": "brest",
    "horizonDays": 7,
    "criterion": "rain",
    "periodStart": "2026-05-01",
    "periodEnd": "2026-06-07",
    "score": 72.8,
    "sampleCount": 34,
    "coverageRate": 0.81,
    "confidence": "medium",
    "computedAt": "2026-06-08T01:30:00Z"
  }
]
```

### `GET /api/scores/timeseries`

Paramètres : `sourceCode`, `citySlug`, `horizonDays`, `criterion`, `periodStart`, `periodEnd`, `bucket=day|week|month`.

## Prévisions et observations

### `GET /api/forecasts`

Paramètres : `citySlug`, `sourceCode`, `targetDate`, `horizonDays`.

Retourne les prévisions normalisées et le statut des champs.

### `GET /api/observations`

Paramètres : `citySlug`, `stationCode`, `dateStart`, `dateEnd`.

Retourne les observations officielles validées pour une journée civile.

### `GET /api/comparisons`

Paramètres : `citySlug`, `sourceCode`, `targetDate`, `horizonDays`.

Retourne les écarts prévision/réalité par critère.

## Jobs et collecte

Ces routes peuvent être réservées à un usage interne ou protégées par une clé d'administration.

### `POST /api/jobs/collect-forecasts`

```json
{ "targetDate": "auto", "sourceCodes": ["meteofrance"], "citySlugs": ["paris"] }
```

### `POST /api/jobs/collect-observations`

```json
{ "date": "yesterday", "citySlugs": [] }
```

### `POST /api/jobs/compute-scores`

```json
{ "date": "yesterday", "force": false }
```

### `POST /api/jobs/daily-pipeline`

Exécute collecte prévisions, collecte observations de la veille et scoring.

## Codes de statut métier

### `availabilityStatus`

- `available` : donnée exploitable ;
- `missing_forecast` : prévision absente ;
- `missing_observation` : observation absente ;
- `not_measured` : station ne mesure pas ce critère ;
- `not_supported` : source ne fournit pas ce critère ;
- `partial` : donnée partiellement exploitable ;
- `invalid` : donnée collectée mais incohérente.

### `confidence`

- `high` : couverture >= 85% et au moins 30 comparaisons ;
- `medium` : couverture >= 60% et au moins 10 comparaisons ;
- `low` : sinon.
