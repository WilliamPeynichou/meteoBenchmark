import type {
  BenchmarkSummary,
  City,
  ConditionCategory,
  ForecastComparison,
  HorizonDays,
  Methodology,
  ScoreRecord,
  TrendPoint,
  WeatherCriterion,
  WeatherSource,
  WeatherStation,
} from '../types/weather';
import { clampScore } from '../utils/benchmark';

const today = new Date('2025-02-15T08:00:00+01:00');

export const demoCities: City[] = [
  {
    id: 'paris',
    name: 'Paris',
    region: 'Île-de-France',
    climateZone: 'Bassin parisien urbain',
    latitude: 48.8566,
    longitude: 2.3522,
    altitudeM: 35,
    population: 2148000,
    stationId: 'station-paris-montsouris',
  },
  {
    id: 'marseille',
    name: 'Marseille',
    region: 'Provence-Alpes-Côte d’Azur',
    climateZone: 'Méditerranéen littoral',
    latitude: 43.2965,
    longitude: 5.3698,
    altitudeM: 12,
    population: 873000,
    stationId: 'station-marseille-marignane',
  },
  {
    id: 'lille',
    name: 'Lille',
    region: 'Hauts-de-France',
    climateZone: 'Océanique nord',
    latitude: 50.6292,
    longitude: 3.0573,
    altitudeM: 27,
    population: 236000,
    stationId: 'station-lille-lesquin',
  },
  {
    id: 'brest',
    name: 'Brest',
    region: 'Bretagne',
    climateZone: 'Océanique côtier venté',
    latitude: 48.3904,
    longitude: -4.4861,
    altitudeM: 34,
    population: 139000,
    stationId: 'station-brest-guipavas',
  },
  {
    id: 'grenoble',
    name: 'Grenoble',
    region: 'Auvergne-Rhône-Alpes',
    climateZone: 'Alpin vallée',
    latitude: 45.1885,
    longitude: 5.7245,
    altitudeM: 212,
    population: 158000,
    stationId: 'station-grenoble-st-geoirs',
  },
  {
    id: 'strasbourg',
    name: 'Strasbourg',
    region: 'Grand Est',
    climateZone: 'Semi-continental',
    latitude: 48.5734,
    longitude: 7.7521,
    altitudeM: 142,
    population: 291000,
    stationId: 'station-strasbourg-entzheim',
  },
  {
    id: 'toulouse',
    name: 'Toulouse',
    region: 'Occitanie',
    climateZone: 'Sud-ouest continentalisé',
    latitude: 43.6047,
    longitude: 1.4442,
    altitudeM: 146,
    population: 498000,
    stationId: 'station-toulouse-blagnac',
  },
  {
    id: 'nice',
    name: 'Nice',
    region: 'Provence-Alpes-Côte d’Azur',
    climateZone: 'Méditerranéen azuréen',
    latitude: 43.7102,
    longitude: 7.262,
    altitudeM: 18,
    population: 342000,
    stationId: 'station-nice-cote-azur',
  },
];

export const demoStations: WeatherStation[] = [
  {
    id: 'station-paris-montsouris',
    name: 'Paris-Montsouris',
    officialId: '07156',
    provider: 'Météo-France / station SYNOP',
    cityId: 'paris',
    latitude: 48.821,
    longitude: 2.337,
    altitudeM: 75,
    distanceKm: 4.4,
    reliabilityLevel: 'high',
    dataCompletenessPct: 0.98,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: ['Environnement urbain : îlot de chaleur possible sur certaines nuits.'],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-marseille-marignane',
    name: 'Marseille-Marignane',
    officialId: '07650',
    provider: 'Météo-France / station SYNOP',
    cityId: 'marseille',
    latitude: 43.437,
    longitude: 5.216,
    altitudeM: 9,
    distanceKm: 21.7,
    reliabilityLevel: 'medium',
    dataCompletenessPct: 0.95,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: ['Station aéroportuaire plus exposée au vent que le centre-ville.'],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-lille-lesquin',
    name: 'Lille-Lesquin',
    officialId: '07015',
    provider: 'Météo-France / station SYNOP',
    cityId: 'lille',
    latitude: 50.57,
    longitude: 3.097,
    altitudeM: 47,
    distanceKm: 7.5,
    reliabilityLevel: 'high',
    dataCompletenessPct: 0.97,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: [],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-brest-guipavas',
    name: 'Brest-Guipavas',
    officialId: '07110',
    provider: 'Météo-France / station SYNOP',
    cityId: 'brest',
    latitude: 48.444,
    longitude: -4.412,
    altitudeM: 99,
    distanceKm: 8.5,
    reliabilityLevel: 'high',
    dataCompletenessPct: 0.96,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: ['Topographie littorale : pluies et rafales très localisées.'],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-grenoble-st-geoirs',
    name: 'Grenoble-Alpes-Isère',
    officialId: '07486',
    provider: 'Météo-France / station SYNOP',
    cityId: 'grenoble',
    latitude: 45.363,
    longitude: 5.329,
    altitudeM: 384,
    distanceKm: 36.2,
    reliabilityLevel: 'medium',
    dataCompletenessPct: 0.91,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: [
      'Station éloignée du centre et plus haute en altitude.',
      'Les inversions de vallée peuvent limiter la représentativité température.',
    ],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-strasbourg-entzheim',
    name: 'Strasbourg-Entzheim',
    officialId: '07190',
    provider: 'Météo-France / station SYNOP',
    cityId: 'strasbourg',
    latitude: 48.549,
    longitude: 7.64,
    altitudeM: 150,
    distanceKm: 10.1,
    reliabilityLevel: 'high',
    dataCompletenessPct: 0.97,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: [],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-toulouse-blagnac',
    name: 'Toulouse-Blagnac',
    officialId: '07630',
    provider: 'Météo-France / station SYNOP',
    cityId: 'toulouse',
    latitude: 43.621,
    longitude: 1.379,
    altitudeM: 151,
    distanceKm: 6.1,
    reliabilityLevel: 'high',
    dataCompletenessPct: 0.96,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: [],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
  {
    id: 'station-nice-cote-azur',
    name: 'Nice-Côte d’Azur',
    officialId: '07690',
    provider: 'Météo-France / station SYNOP',
    cityId: 'nice',
    latitude: 43.648,
    longitude: 7.209,
    altitudeM: 2,
    distanceKm: 7.8,
    reliabilityLevel: 'medium',
    dataCompletenessPct: 0.93,
    measuredCriteria: ['temperature', 'rain', 'wind', 'conditions'],
    missingCriteria: [],
    warnings: ['Station littorale aéroportuaire : brises marines plus marquées.'],
    lastObservationAt: '2025-02-14T23:59:00+01:00',
  },
];

export const demoSources: WeatherSource[] = [
  {
    id: 'meteofrance',
    name: 'Météo-France',
    shortName: 'Météo-France',
    type: 'public',
    website: 'https://meteofrance.com',
    accessMode: 'open-data',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'Données publiques/API ou open data lorsque disponibles ; pas de scraping obligatoire en V1.',
    updateFrequency: 'Plusieurs fois par jour, snapshot quotidien conservé.',
    description: 'Service météorologique national, utilisé comme source de prévisions comparée aux observations officielles.',
  },
  {
    id: 'lachainemeteo',
    name: 'La Chaîne Météo',
    shortName: 'LCM',
    type: 'private',
    website: 'https://www.lachainemeteo.com',
    accessMode: 'api',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'À brancher via API/licence si disponible ; scraping évité par défaut.',
    updateFrequency: 'Snapshot quotidien V1.',
    description: 'Source française grand public avec prévisions détaillées, comparée par ville et horizon.',
  },
  {
    id: 'weathercom',
    name: 'The Weather Channel',
    shortName: 'Weather.com',
    type: 'private',
    website: 'https://weather.com',
    accessMode: 'api',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'Connecteur API à contractualiser ; données démo déterministes en développement.',
    updateFrequency: 'Snapshot quotidien V1.',
    description: 'Source internationale populaire, intéressante pour comparer la fiabilité à long terme.',
  },
  {
    id: 'accuweather',
    name: 'AccuWeather',
    shortName: 'AccuWeather',
    type: 'private',
    website: 'https://www.accuweather.com',
    accessMode: 'api',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'Connecteur API si licence active ; pas de scraping sans autorisation.',
    updateFrequency: 'Snapshot quotidien V1.',
    description: 'Acteur international avec prévisions longue échéance très consultées.',
  },
  {
    id: 'openmeteo',
    name: 'Open-Meteo',
    shortName: 'Open-Meteo',
    type: 'model',
    website: 'https://open-meteo.com',
    accessMode: 'api',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'API ouverte utilisée comme collecteur technique ou baseline modèle.',
    updateFrequency: 'Quotidien ou plus selon quotas.',
    description: 'API ouverte multi-modèles, utile comme référence technique reproductible.',
  },
  {
    id: 'windy',
    name: 'Windy / ECMWF',
    shortName: 'Windy',
    type: 'model',
    website: 'https://www.windy.com',
    accessMode: 'api',
    forecastHorizons: [1, 3, 5, 7, 10, 15],
    availableCriteria: ['global', 'temperature', 'rain', 'wind', 'conditions'],
    legalNote: 'Accès API/licence selon usage ; met l’accent sur les modèles et le vent.',
    updateFrequency: 'Snapshot quotidien V1.',
    description: 'Approche modèle, souvent consultée pour le vent, la pluie et les situations dynamiques.',
  },
];

const criteria: WeatherCriterion[] = ['global', 'temperature', 'rain', 'wind', 'conditions'];
const horizons: HorizonDays[] = [1, 3, 5, 7, 10, 15];

const sourceBase: Record<string, number> = {
  meteofrance: 84,
  lachainemeteo: 81,
  openmeteo: 79,
  windy: 77,
  weathercom: 75,
  accuweather: 74,
};

const sourceStrength: Record<string, Partial<Record<WeatherCriterion, number>>> = {
  meteofrance: { temperature: 4, rain: 3, wind: 1, conditions: 2 },
  lachainemeteo: { temperature: 2, rain: 2, wind: 0, conditions: 3 },
  openmeteo: { temperature: 3, rain: 0, wind: 2, conditions: -1 },
  windy: { temperature: 0, rain: 1, wind: 5, conditions: -2 },
  weathercom: { temperature: 0, rain: -1, wind: 0, conditions: 1 },
  accuweather: { temperature: 1, rain: -2, wind: -1, conditions: 2 },
};

const horizonPenalty: Record<HorizonDays, number> = {
  1: 0,
  3: 4,
  5: 8,
  7: 12,
  10: 17,
  15: 24,
};

const cityDifficulty: Record<string, number> = {
  paris: 0,
  marseille: 2,
  lille: 1,
  brest: 6,
  grenoble: 7,
  strasbourg: 2,
  toulouse: 3,
  nice: 3,
};

const cityCriterionAdjustment: Record<string, Partial<Record<WeatherCriterion, number>>> = {
  brest: { rain: -5, wind: -4, conditions: -3 },
  grenoble: { temperature: -4, wind: -3, rain: -2 },
  marseille: { wind: -3, rain: -1 },
  nice: { rain: -2, wind: -2 },
  lille: { rain: -2, conditions: -1 },
};

function deterministicNoise(...tokens: Array<string | number>): number {
  const key = tokens.join('|');
  let hash = 0;
  for (let index = 0; index < key.length; index += 1) {
    hash = (hash * 31 + key.charCodeAt(index)) % 9973;
  }
  return (hash % 13) - 6;
}

function scoreFor(sourceId: string, cityId: string, horizon: HorizonDays, criterion: WeatherCriterion): number {
  if (criterion === 'global') {
    const weighted =
      scoreFor(sourceId, cityId, horizon, 'temperature') * 0.35 +
      scoreFor(sourceId, cityId, horizon, 'rain') * 0.35 +
      scoreFor(sourceId, cityId, horizon, 'wind') * 0.15 +
      scoreFor(sourceId, cityId, horizon, 'conditions') * 0.15;
    return clampScore(weighted);
  }

  const score =
    sourceBase[sourceId] +
    (sourceStrength[sourceId]?.[criterion] ?? 0) -
    horizonPenalty[horizon] -
    cityDifficulty[cityId] +
    (cityCriterionAdjustment[cityId]?.[criterion] ?? 0) +
    deterministicNoise(sourceId, cityId, horizon, criterion) * 0.8;

  return clampScore(Math.round(score * 10) / 10);
}

export const demoScores: ScoreRecord[] = demoSources.flatMap((source) =>
  demoCities.flatMap((city) =>
    horizons.flatMap((horizon) =>
      criteria.map((criterion) => {
        const score = scoreFor(source.id, city.id, horizon, criterion);
        const sampleSize = Math.max(4, 38 - horizon + deterministicNoise(source.id, city.id, criterion) + (criterion === 'global' ? 8 : 0));
        const coverage = Math.max(
          0.45,
          Math.min(1, 0.95 - horizon * 0.012 - cityDifficulty[city.id] * 0.008 + deterministicNoise(city.id, criterion) * 0.006),
        );
        const confidence = Math.max(0.35, Math.min(0.99, coverage * 0.75 + Math.min(sampleSize, 60) / 240));
        const missingFields = [
          ...(criterion === 'rain' && source.id === 'accuweather' ? ['probabilité horaire de pluie'] : []),
          ...(criterion === 'wind' && source.id === 'weathercom' ? ['direction rafales'] : []),
          ...(city.id === 'grenoble' && ['wind', 'global'].includes(criterion) ? ['station éloignée du centre'] : []),
          ...(horizon === 15 && criterion !== 'global' ? ['incertitude naturelle J-15'] : []),
        ];

        return {
          id: `${source.id}-${city.id}-${horizon}-${criterion}`,
          sourceId: source.id,
          cityId: city.id,
          horizonDays: horizon,
          criterion,
          score,
          sampleSize,
          coverage: Math.round(coverage * 100) / 100,
          confidence: Math.round(confidence * 100) / 100,
          status: coverage > 0.82 ? 'complete' : coverage > 0.62 ? 'partial' : 'insufficient',
          periodStart: '2024-10-01',
          periodEnd: '2025-02-14',
          missingFields,
          updatedAt: today.toISOString(),
          temperatureMaeC: criterion === 'temperature' || criterion === 'global' ? Math.round((4.9 - score / 24) * 10) / 10 : undefined,
          tempMinMaeC: criterion === 'temperature' ? Math.round((4.5 - score / 26) * 10) / 10 : undefined,
          tempMaxMaeC: criterion === 'temperature' ? Math.round((5.1 - score / 25) * 10) / 10 : undefined,
          rainOccurrenceAccuracyPct: criterion === 'rain' || criterion === 'global' ? Math.round((score * 0.92 + 6) * 10) / 10 : undefined,
          rainVolumeMaeMm: criterion === 'rain' ? Math.round((12 - score / 10) * 10) / 10 : undefined,
          windSpeedMaeKmh: criterion === 'wind' ? Math.round((28 - score / 4) * 10) / 10 : undefined,
          gustMaeKmh: criterion === 'wind' ? Math.round((43 - score / 3) * 10) / 10 : undefined,
          conditionAccuracyPct: criterion === 'conditions' || criterion === 'global' ? Math.round((score * 0.88 + 4) * 10) / 10 : undefined,
        } satisfies ScoreRecord;
      }),
    ),
  ),
);

const trendMonths = ['2024-10-01', '2024-11-01', '2024-12-01', '2025-01-01', '2025-02-01'];

export const demoTrends: TrendPoint[] = demoSources.flatMap((source) =>
  demoCities.slice(0, 5).flatMap((city) =>
    horizons.flatMap((horizon) =>
      criteria.flatMap((criterion) =>
        trendMonths.map((date, monthIndex) => ({
          date,
          sourceId: source.id,
          cityId: city.id,
          horizonDays: horizon,
          criterion,
          score: clampScore(
            Math.round((scoreFor(source.id, city.id, horizon, criterion) + deterministicNoise(source.id, city.id, date) + monthIndex * 0.9) * 10) /
              10,
          ),
        })),
      ),
    ),
  ),
);

const conditions: ConditionCategory[] = ['sunny', 'cloudy', 'overcast', 'fog', 'rain', 'storm', 'snow'];

export const demoComparisons: ForecastComparison[] = demoSources.flatMap((source) =>
  demoCities.slice(0, 6).flatMap((city) =>
    horizons.slice(0, 4).map((horizon, index) => {
      const baseTemp = city.latitude > 47 ? 7 : 12;
      const observedMin = baseTemp - 3 + index + deterministicNoise(city.id, 'min', index) * 0.2;
      const observedMax = baseTemp + 5 + index + deterministicNoise(city.id, 'max', index) * 0.25;
      const score = scoreFor(source.id, city.id, horizon, 'global');
      const tempError = Math.max(0.3, (100 - score) / 24);
      const rainObserved = Math.max(0, deterministicNoise(city.id, horizon, 'rain') + (['brest', 'lille'].includes(city.id) ? 4 : 1));
      const rainForecast = Math.max(0, rainObserved + deterministicNoise(source.id, city.id, horizon, 'rain-forecast') * 0.7);
      const windObserved = Math.max(4, 12 + deterministicNoise(city.id, horizon, 'wind') * 1.8 + (city.id === 'brest' ? 9 : 0));
      const windForecast = Math.max(4, windObserved + deterministicNoise(source.id, city.id, horizon, 'wind-forecast') * 1.1);
      const conditionObserved = conditions[Math.abs(deterministicNoise(city.id, horizon, 'condition')) % conditions.length];
      const conditionForecast =
        score > 78 ? conditionObserved : conditions[Math.abs(deterministicNoise(source.id, city.id, horizon, 'condition-f')) % conditions.length];
      const targetDate = new Date(today);
      targetDate.setDate(today.getDate() - index - 1);
      const collectedAt = new Date(targetDate);
      collectedAt.setDate(targetDate.getDate() - horizon);

      return {
        id: `${source.id}-${city.id}-${horizon}-${targetDate.toISOString().slice(0, 10)}`,
        targetDate: targetDate.toISOString().slice(0, 10),
        collectedAt: collectedAt.toISOString(),
        observedAt: `${targetDate.toISOString().slice(0, 10)}T23:59:00+01:00`,
        sourceId: source.id,
        cityId: city.id,
        horizonDays: horizon,
        status: score > 70 ? 'complete' : 'partial',
        conditionForecast,
        conditionObserved,
        tempMinForecastC: Math.round((observedMin + deterministicNoise(source.id, city.id, horizon, 'temp-min') * tempError * 0.2) * 10) / 10,
        tempMinObservedC: Math.round(observedMin * 10) / 10,
        tempMaxForecastC: Math.round((observedMax + deterministicNoise(source.id, city.id, horizon, 'temp-max') * tempError * 0.25) * 10) / 10,
        tempMaxObservedC: Math.round(observedMax * 10) / 10,
        rainForecastMm: Math.round(rainForecast * 10) / 10,
        rainObservedMm: Math.round(rainObserved * 10) / 10,
        rainProbabilityPct: Math.max(5, Math.min(95, Math.round(rainForecast * 10 + 25))),
        windForecastKmh: Math.round(windForecast * 10) / 10,
        windObservedKmh: Math.round(windObserved * 10) / 10,
        summary: score > 82 ? 'Prévision proche de la station officielle.' : score > 68 ? 'Écarts modérés, comparaison partielle à surveiller.' : 'Écart significatif sur au moins un critère.',
        missingFields: score < 65 ? ['probabilité horaire ou rafales non disponibles'] : [],
      } satisfies ForecastComparison;
    }),
  ),
);

export const demoMethodology: Methodology = {
  version: 'v1.0-demo',
  civilDayTimezone: 'Europe/Paris, journée civile 00:00–23:59',
  horizons,
  weights: [
    {
      criterion: 'temperature',
      weight: 0.35,
      description: 'Écart absolu moyen sur températures min/max et moyenne si disponible.',
    },
    {
      criterion: 'rain',
      weight: 0.35,
      description: 'Occurrence pluie/non-pluie puis erreur de quantité, avec seuils petite/modérée/forte pluie.',
    },
    {
      criterion: 'wind',
      weight: 0.15,
      description: 'Écart sur vent moyen, rafales et direction lorsque la station les mesure.',
    },
    {
      criterion: 'conditions',
      weight: 0.15,
      description: 'Pictogrammes des sources convertis vers catégories communes.',
    },
  ],
  scoreScale: '0 à 100 : 100 = prévision très proche de l’observation validée ; 0 = erreur majeure ou comparaison impossible.',
  missingDataRules: [
    'Une prévision absente n’est pas traitée comme une prévision fausse : elle réduit la couverture et la confiance.',
    'Une observation absente ou non mesurée par la station exclut le critère du score de la ville concernée.',
    'Chaque score affiche son échantillon, sa couverture et les champs manquants pour éviter un classement trompeur.',
  ],
  stationSelectionRules: [
    'Station officielle la plus proche de la ville pour la V1.',
    'Avertissement si la station est éloignée, trop différente en altitude ou incomplète.',
    'Les observations sont récupérées après la fin de la journée civile, idéalement à J+1.',
  ],
  limitations: [
    'La pluie est très locale et peut ne pas être représentée parfaitement par une seule station.',
    'Les pictogrammes restent subjectifs malgré l’harmonisation.',
    'Les prévisions J-15 sont naturellement plus incertaines que les prévisions J-1.',
    'Certaines sources nécessitent une API/licence pour un usage réel ; les données de démo ne remplacent pas la collecte officielle.',
  ],
  generatedFrom: 'Plan benchmark météo React TypeScript / Python',
};

export const demoBenchmarkSummary: BenchmarkSummary = {
  generatedAt: today.toISOString(),
  periodStart: '2024-10-01',
  periodEnd: '2025-02-14',
  cities: demoCities,
  stations: demoStations,
  sources: demoSources,
  scores: demoScores,
  trends: demoTrends,
  comparisons: demoComparisons,
  methodology: demoMethodology,
};
