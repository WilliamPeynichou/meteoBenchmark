import { demoBenchmarkSummary } from './mockData';
import type {
  BenchmarkSummary,
  City,
  ComparisonStatus,
  ConditionCategory,
  ForecastComparison,
  HorizonDays,
  Methodology,
  ScoreRecord,
  ScoreStatus,
  TrendPoint,
  WeatherCriterion,
  WeatherSource,
  WeatherStation,
} from '../types/weather';
import { HORIZONS, WEATHER_CRITERIA } from '../types/weather';

const DEFAULT_API_PREFIX = '/api';
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_PREFIX).replace(/\/$/, '');

export type DataOrigin = 'api' | 'demo';

export interface BenchmarkLoadResult {
  summary: BenchmarkSummary;
  origin: DataOrigin;
  notices: string[];
}

type UnknownRecord = Record<string, unknown>;

interface FetchOptions {
  signal?: AbortSignal;
  optional?: boolean;
}

function isRecord(value: unknown): value is UnknownRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isRecordArray(value: unknown): UnknownRecord[] {
  return Array.isArray(value) ? value.filter(isRecord) : [];
}

function asString(value: unknown, fallback = ''): string {
  if (value === null || value === undefined) return fallback;
  return String(value);
}

function asNumber(value: unknown, fallback = 0): number {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return fallback;
}

function asOptionalNumber(value: unknown): number | undefined {
  if (value === null || value === undefined || value === '') return undefined;
  const parsed = asNumber(value, Number.NaN);
  return Number.isNaN(parsed) ? undefined : parsed;
}

function asStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.map((item) => asString(item)).filter(Boolean);
}

function normalizeCriterion(value: unknown): WeatherCriterion | undefined {
  const criterion = asString(value).replace('-', '_');
  return WEATHER_CRITERIA.includes(criterion as WeatherCriterion) ? (criterion as WeatherCriterion) : undefined;
}

function normalizeCriterionArray(value: unknown, includeGlobal = false): WeatherCriterion[] {
  const normalized = asStringArray(value)
    .map(normalizeCriterion)
    .filter((criterion): criterion is WeatherCriterion => Boolean(criterion));
  const unique = Array.from(new Set(normalized));
  if (includeGlobal && !unique.includes('global')) return ['global', ...unique];
  return unique;
}

function normalizeHorizon(value: unknown): HorizonDays | undefined {
  const horizon = asNumber(value, Number.NaN);
  return HORIZONS.includes(horizon as HorizonDays) ? (horizon as HorizonDays) : undefined;
}

function normalizeHorizonArray(value: unknown): HorizonDays[] {
  const horizons = Array.isArray(value) ? value : [];
  const normalized = horizons
    .map(normalizeHorizon)
    .filter((horizon): horizon is HorizonDays => Boolean(horizon));
  return normalized.length > 0 ? Array.from(new Set(normalized)) : [...HORIZONS];
}

function confidenceToNumber(value: unknown, coverage = 0): number {
  if (typeof value === 'number') return Math.max(0, Math.min(1, value));
  const confidence = asString(value).toLowerCase();
  if (confidence === 'high') return 0.9;
  if (confidence === 'medium') return 0.7;
  if (confidence === 'low') return 0.45;
  return Math.max(0.25, Math.min(0.95, coverage));
}

function statusFromCoverage(coverage: number, sampleSize = 0): ScoreStatus {
  if (coverage >= 0.85 && sampleSize >= 30) return 'complete';
  if (coverage >= 0.6 && sampleSize >= 10) return 'partial';
  return 'insufficient';
}

function normalizeScoreStatus(value: unknown, coverage: number, sampleSize: number): ScoreStatus {
  const status = asString(value).toLowerCase();
  if (status === 'complete' || status === 'partial' || status === 'insufficient') return status;
  return statusFromCoverage(coverage, sampleSize);
}

function normalizeComparisonStatus(value: unknown): ComparisonStatus {
  const status = asString(value).toLowerCase();
  if (
    status === 'complete' ||
    status === 'partial' ||
    status === 'missing_forecast' ||
    status === 'missing_observation' ||
    status === 'not_comparable'
  ) {
    return status;
  }
  if (status === 'available') return 'complete';
  return 'partial';
}

function normalizeCondition(value: unknown): ConditionCategory | undefined {
  if (value === null || value === undefined || value === '') return undefined;
  const raw = asString(value).toLowerCase().replace('-', '_');
  const aliases: Record<string, ConditionCategory> = {
    clear: 'clear',
    sunny: 'sunny',
    partly_cloudy: 'partly_cloudy',
    cloudy: 'cloudy',
    overcast: 'overcast',
    fog: 'fog',
    light_rain: 'light_rain',
    rain: 'rain',
    heavy_rain: 'heavy_rain',
    storm: 'storm',
    thunderstorm: 'thunderstorm',
    snow: 'snow',
    mixed: 'mixed',
    unknown: 'unknown',
  };
  return aliases[raw] ?? 'unknown';
}

function urlFor(path: string, params?: Record<string, string | number | boolean | null | undefined>): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  const base = API_BASE_URL.endsWith('/api') ? API_BASE_URL : `${API_BASE_URL}${DEFAULT_API_PREFIX}`;
  const url = new URL(`${base}${normalizedPath.replace(/^\/api/, '')}`, window.location.origin);

  Object.entries(params ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      url.searchParams.set(key, String(value));
    }
  });

  return url.toString();
}

async function fetchJson<T>(
  path: string,
  params?: Record<string, string | number | boolean | null | undefined>,
  options: FetchOptions = {},
): Promise<T | undefined> {
  const response = await fetch(urlFor(path, params), {
    headers: {
      Accept: 'application/json',
    },
    signal: options.signal,
  });

  if (!response.ok) {
    if (options.optional && response.status === 404) return undefined;
    throw new Error(`Erreur API ${response.status} sur ${path}`);
  }

  return (await response.json()) as T;
}

export function normalizeCity(payload: UnknownRecord): City {
  const referenceStation = isRecord(payload.referenceStation) ? payload.referenceStation : undefined;
  const slug = asString(payload.slug ?? payload.id);
  const referenceStationId = asString(
    payload.referenceStationId ?? payload.reference_station_id ?? referenceStation?.code ?? referenceStation?.id ?? payload.stationId,
    `${slug}-station`,
  );

  return {
    id: slug,
    name: asString(payload.name, slug),
    region: asString(payload.region, 'France'),
    climateZone: asString(payload.climateType ?? payload.climate_type ?? payload.climateZone, 'non renseigné'),
    latitude: asNumber(payload.latitude),
    longitude: asNumber(payload.longitude),
    altitudeM: asNumber(payload.altitudeM ?? payload.altitude_m),
    population: asOptionalNumber(payload.population),
    stationId: referenceStationId,
  };
}

export function normalizeStation(payload: UnknownRecord, cityHint?: UnknownRecord): WeatherStation {
  const citySlug = asString(payload.citySlug ?? payload.city_slug ?? payload.cityId ?? payload.city_id ?? cityHint?.slug ?? cityHint?.id);
  const cityReference = cityHint ? normalizeCity(cityHint) : undefined;
  const stationId = asString(payload.code ?? payload.officialId ?? payload.id ?? cityReference?.stationId, `${citySlug}-station`);
  const measuredCriteria = normalizeCriterionArray(payload.availableMetrics ?? payload.available_metrics ?? payload.measuredCriteria ?? payload.measures);
  const allStationCriteria = WEATHER_CRITERIA.filter((criterion) => criterion !== 'global');
  const missingCriteria = allStationCriteria.filter((criterion) => !measuredCriteria.includes(criterion));
  const warnings = [
    ...asStringArray(payload.warnings),
    ...asStringArray(cityHint?.stationWarnings ?? cityHint?.station_warnings),
  ];

  return {
    id: stationId,
    name: asString(payload.name, 'Station officielle'),
    officialId: asString(payload.code ?? payload.officialId ?? payload.official_id ?? stationId, stationId),
    provider: asString(payload.network ?? payload.provider ?? payload.official_network, 'Météo-France'),
    cityId: citySlug,
    latitude: asNumber(payload.latitude),
    longitude: asNumber(payload.longitude),
    altitudeM: asNumber(payload.altitudeM ?? payload.altitude_m),
    distanceKm: asNumber(payload.distanceKm ?? payload.distance_km ?? payload.distance_to_city_km ?? cityHint?.stationDistanceKm ?? cityHint?.station_distance_km),
    reliabilityLevel: asString(payload.reliabilityLevel ?? payload.reliability_level, 'medium') as WeatherStation['reliabilityLevel'],
    dataCompletenessPct: asNumber(payload.dataCompletenessPct ?? payload.data_completeness_pct ?? payload.completenessRate, 0.95),
    measuredCriteria,
    missingCriteria,
    warnings,
    lastObservationAt: asString(payload.lastObservationAt ?? payload.last_observation_at, undefined as unknown as string),
  };
}

export function normalizeSource(payload: UnknownRecord): WeatherSource {
  const id = asString(payload.code ?? payload.id);
  return {
    id,
    name: asString(payload.name ?? payload.displayName ?? payload.display_name, id),
    shortName: asString(payload.shortName ?? payload.short_name ?? payload.name ?? payload.display_name ?? id, id),
    type: asString(payload.type ?? payload.sourceType ?? payload.source_type, 'demo') as WeatherSource['type'],
    website: asString(payload.websiteUrl ?? payload.website_url ?? payload.website, ''),
    accessMode: asString(payload.accessMode ?? payload.access_mode, 'demo') as WeatherSource['accessMode'],
    forecastHorizons: normalizeHorizonArray(payload.supportsHorizons ?? payload.supports_horizons ?? payload.forecastHorizons),
    availableCriteria: normalizeCriterionArray(payload.supportedMetrics ?? payload.supported_metrics ?? payload.availableCriteria, true),
    legalNote: asString(payload.legalNotes ?? payload.legal_notes ?? payload.legalNote, 'Vérifier les conditions d’accès avant production.'),
    updateFrequency: asString(payload.updateFrequency ?? payload.update_frequency, 'Snapshot quotidien'),
    description: asString(payload.description ?? payload.notes, 'Source météo comparée par ville, horizon et critère.'),
  };
}

export function normalizeScore(payload: UnknownRecord): ScoreRecord {
  const sourceId = asString(payload.sourceCode ?? payload.source_code ?? payload.sourceId ?? payload.source_id);
  const cityId = asString(payload.citySlug ?? payload.city_slug ?? payload.cityId ?? payload.city_id, 'national');
  const horizonDays = normalizeHorizon(payload.horizonDays ?? payload.horizon_days) ?? 1;
  const criterion = normalizeCriterion(payload.criterion) ?? 'global';
  const sampleSize = asNumber(payload.sampleCount ?? payload.sample_count ?? payload.sampleSize ?? payload.sample_size);
  const coverage = asNumber(payload.coverageRate ?? payload.coverage_rate ?? payload.coverage, 0);
  const score = asNumber(payload.score, 0);
  const confidence = confidenceToNumber(payload.confidence, coverage);

  return {
    id: asString(payload.id, `${sourceId}-${cityId}-${horizonDays}-${criterion}`),
    sourceId,
    cityId,
    horizonDays,
    criterion,
    score,
    sampleSize,
    coverage,
    confidence,
    status: normalizeScoreStatus(payload.status ?? payload.availabilityStatus ?? payload.availability_status, coverage, sampleSize),
    periodStart: asString(payload.periodStart ?? payload.period_start, ''),
    periodEnd: asString(payload.periodEnd ?? payload.period_end, ''),
    missingFields: asStringArray(payload.missingFields ?? payload.missing_fields),
    updatedAt: asString(payload.computedAt ?? payload.computed_at ?? payload.updatedAt ?? payload.updated_at, new Date().toISOString()),
    temperatureMaeC: asOptionalNumber(payload.temperatureMaeC ?? payload.temperature_mae_c),
    tempMinMaeC: asOptionalNumber(payload.tempMinMaeC ?? payload.temp_min_mae_c),
    tempMaxMaeC: asOptionalNumber(payload.tempMaxMaeC ?? payload.temp_max_mae_c),
    rainOccurrenceAccuracyPct: asOptionalNumber(payload.rainOccurrenceAccuracyPct ?? payload.rain_occurrence_accuracy_pct),
    rainVolumeMaeMm: asOptionalNumber(payload.rainVolumeMaeMm ?? payload.rain_volume_mae_mm),
    windSpeedMaeKmh: asOptionalNumber(payload.windSpeedMaeKmh ?? payload.wind_speed_mae_kmh),
    gustMaeKmh: asOptionalNumber(payload.gustMaeKmh ?? payload.gust_mae_kmh),
    conditionAccuracyPct: asOptionalNumber(payload.conditionAccuracyPct ?? payload.condition_accuracy_pct),
  };
}

export function normalizeTrend(payload: UnknownRecord): TrendPoint {
  return {
    date: asString(payload.date ?? payload.bucketStart ?? payload.bucket_start ?? payload.periodStart ?? payload.period_start),
    sourceId: asString(payload.sourceCode ?? payload.source_code ?? payload.sourceId ?? payload.source_id),
    cityId: asString(payload.citySlug ?? payload.city_slug ?? payload.cityId ?? payload.city_id, 'national'),
    horizonDays: normalizeHorizon(payload.horizonDays ?? payload.horizon_days) ?? 1,
    criterion: normalizeCriterion(payload.criterion) ?? 'global',
    score: asNumber(payload.score),
  };
}

export function normalizeComparison(payload: UnknownRecord): ForecastComparison {
  const sourceId = asString(payload.sourceCode ?? payload.source_code ?? payload.sourceId ?? payload.source_id);
  const cityId = asString(payload.citySlug ?? payload.city_slug ?? payload.cityId ?? payload.city_id);
  const horizonDays = normalizeHorizon(payload.horizonDays ?? payload.horizon_days) ?? 1;
  const targetDate = asString(payload.targetDate ?? payload.target_date ?? payload.date);

  return {
    id: asString(payload.id, `${sourceId}-${cityId}-${horizonDays}-${targetDate}`),
    targetDate,
    collectedAt: asString(payload.collectedAt ?? payload.collected_at, ''),
    observedAt: asString(payload.observedAt ?? payload.observed_at ?? payload.validatedAt ?? payload.validated_at, ''),
    sourceId,
    cityId,
    horizonDays,
    status: normalizeComparisonStatus(payload.status ?? payload.availabilityStatus ?? payload.availability_status),
    conditionForecast: normalizeCondition(payload.conditionForecast ?? payload.condition_forecast ?? payload.forecastCondition ?? payload.condition_code_forecast),
    conditionObserved: normalizeCondition(payload.conditionObserved ?? payload.condition_observed ?? payload.observedCondition ?? payload.condition_code_observed),
    tempMinForecastC: asOptionalNumber(payload.tempMinForecastC ?? payload.temp_min_forecast_c ?? payload.forecastTempMinC),
    tempMinObservedC: asOptionalNumber(payload.tempMinObservedC ?? payload.temp_min_observed_c ?? payload.observedTempMinC),
    tempMaxForecastC: asOptionalNumber(payload.tempMaxForecastC ?? payload.temp_max_forecast_c ?? payload.forecastTempMaxC),
    tempMaxObservedC: asOptionalNumber(payload.tempMaxObservedC ?? payload.temp_max_observed_c ?? payload.observedTempMaxC),
    rainForecastMm: asOptionalNumber(payload.rainForecastMm ?? payload.rain_forecast_mm ?? payload.forecastRainMm),
    rainObservedMm: asOptionalNumber(payload.rainObservedMm ?? payload.rain_observed_mm ?? payload.observedRainMm),
    rainProbabilityPct: asOptionalNumber(payload.rainProbabilityPct ?? payload.rain_probability_pct),
    windForecastKmh: asOptionalNumber(payload.windForecastKmh ?? payload.wind_forecast_kmh ?? payload.forecastWindKmh),
    windObservedKmh: asOptionalNumber(payload.windObservedKmh ?? payload.wind_observed_kmh ?? payload.observedWindKmh),
    summary: asString(payload.summary ?? payload.explanation, 'Comparaison prévision / observation officielle.'),
    missingFields: asStringArray(payload.missingFields ?? payload.missing_fields ?? payload.excludedCriteria ?? payload.excluded_criteria),
  };
}

export function normalizeMethodology(payload: unknown): Methodology {
  if (!isRecord(payload)) return demoBenchmarkSummary.methodology;
  const weights = isRecordArray(payload.weights ?? payload.globalScoreWeights ?? payload.global_score_weights).map((weight) => ({
    criterion: (normalizeCriterion(weight.criterion) ?? 'temperature') as Exclude<WeatherCriterion, 'global'>,
    weight: asNumber(weight.weight),
    description: asString(weight.description),
  }));

  return {
    version: asString(payload.version ?? payload.schemaVersion ?? payload.schema_version, demoBenchmarkSummary.methodology.version),
    civilDayTimezone: asString(payload.civilDayTimezone ?? payload.civil_day_timezone ?? payload.timezone, demoBenchmarkSummary.methodology.civilDayTimezone),
    horizons: normalizeHorizonArray(payload.horizons ?? payload.forecastHorizonsDays ?? payload.forecast_horizons_days),
    weights: weights.length > 0 ? weights : demoBenchmarkSummary.methodology.weights,
    scoreScale: asString(payload.scoreScale ?? payload.score_scale, demoBenchmarkSummary.methodology.scoreScale),
    missingDataRules: asStringArray(payload.missingDataRules ?? payload.missing_data_rules),
    stationSelectionRules: asStringArray(payload.stationSelectionRules ?? payload.station_selection_rules),
    limitations: asStringArray(payload.limitations ?? payload.limits),
    generatedFrom: asString(payload.generatedFrom ?? payload.generated_from, 'API benchmark météo'),
  };
}

function normalizeFullSummary(payload: UnknownRecord): BenchmarkSummary | undefined {
  const citiesPayload = isRecordArray(payload.cities);
  const sourcesPayload = isRecordArray(payload.sources ?? payload.weatherSources ?? payload.weather_sources);
  const scoresPayload = isRecordArray(payload.scores);

  if (citiesPayload.length === 0 || sourcesPayload.length === 0 || scoresPayload.length === 0) {
    return undefined;
  }

  const cities = citiesPayload.map(normalizeCity);
  const stationsFromSummary = isRecordArray(payload.stations).map((station) => normalizeStation(station));
  const stationsFromCities = citiesPayload
    .filter((city) => isRecord(city.referenceStation))
    .map((city) => normalizeStation(city.referenceStation as UnknownRecord, city));
  const stationsById = new Map([...stationsFromSummary, ...stationsFromCities].map((station) => [station.id, station]));
  const period = isRecord(payload.period) ? payload.period : undefined;

  return {
    generatedAt: asString(payload.generatedAt ?? payload.generated_at, new Date().toISOString()),
    periodStart: asString(payload.periodStart ?? payload.period_start ?? period?.start, ''),
    periodEnd: asString(payload.periodEnd ?? payload.period_end ?? period?.end, ''),
    cities,
    stations: Array.from(stationsById.values()),
    sources: sourcesPayload.map(normalizeSource),
    scores: scoresPayload.map(normalizeScore),
    trends: isRecordArray(payload.trends ?? payload.timeseries).map(normalizeTrend),
    comparisons: isRecordArray(payload.comparisons).map(normalizeComparison),
    methodology: normalizeMethodology(payload.methodology),
  };
}

async function loadGranularSummary(signal?: AbortSignal): Promise<BenchmarkSummary> {
  const [citiesPayload, sourcesPayload, stationsPayload, methodologyPayload, scoresPayload, trendPayload, comparisonsPayload] =
    await Promise.all([
      fetchJson<unknown>('/cities', undefined, { signal }),
      fetchJson<unknown>('/sources', undefined, { signal }),
      fetchJson<unknown>('/stations', undefined, { signal, optional: true }).catch(() => undefined),
      fetchJson<unknown>('/methodology', undefined, { signal, optional: true }).catch(() => undefined),
      fetchJson<unknown>('/scores', undefined, { signal }),
      fetchJson<unknown>('/scores/timeseries', { bucket: 'month', criterion: 'global' }, { signal, optional: true }).catch(() => undefined),
      fetchJson<unknown>('/comparisons', undefined, { signal, optional: true }).catch(() => undefined),
    ]);

  const citiesRecords = isRecordArray(citiesPayload);
  const sourcesRecords = isRecordArray(sourcesPayload);
  const scoreRecords = isRecordArray(scoresPayload);

  if (citiesRecords.length === 0 || sourcesRecords.length === 0 || scoreRecords.length === 0) {
    throw new Error('Réponse API incomplète : villes, sources ou scores absents.');
  }

  const cities = citiesRecords.map(normalizeCity);
  const stationsFromEndpoint = isRecordArray(stationsPayload).map((station) => normalizeStation(station));
  const stationsFromCities = citiesRecords
    .filter((city) => isRecord(city.referenceStation))
    .map((city) => normalizeStation(city.referenceStation as UnknownRecord, city));
  const stations = Array.from(new Map([...stationsFromEndpoint, ...stationsFromCities].map((station) => [station.id, station])).values());
  const scores = scoreRecords.map(normalizeScore);
  const sortedPeriods = scores.map((score) => score.periodStart).filter(Boolean).sort();
  const sortedEnds = scores.map((score) => score.periodEnd).filter(Boolean).sort();

  return {
    generatedAt: new Date().toISOString(),
    periodStart: sortedPeriods[0] ?? '',
    periodEnd: sortedEnds[sortedEnds.length - 1] ?? '',
    cities,
    stations,
    sources: sourcesRecords.map(normalizeSource),
    scores,
    trends: isRecordArray(trendPayload).map(normalizeTrend),
    comparisons: isRecordArray(comparisonsPayload).map(normalizeComparison),
    methodology: normalizeMethodology(methodologyPayload),
  };
}

export async function loadBenchmark(signal?: AbortSignal): Promise<BenchmarkLoadResult> {
  const notices: string[] = [];

  try {
    const consolidated = await fetchJson<unknown>('/benchmark/summary', undefined, { signal, optional: true });
    if (isRecord(consolidated)) {
      const normalized = normalizeFullSummary(consolidated);
      if (normalized) {
        return { summary: normalized, origin: 'api', notices };
      }
      notices.push('La vue consolidée API existe mais ne contient pas encore toutes les séries détaillées ; lecture des endpoints granulaires.');
    }

    const summary = await loadGranularSummary(signal);
    return { summary, origin: 'api', notices };
  } catch (error) {
    if (signal?.aborted) throw error;
    notices.push(
      error instanceof Error
        ? `API indisponible ou incomplète (${error.message}) : affichage des données de démonstration.`
        : 'API indisponible : affichage des données de démonstration.',
    );
    return { summary: demoBenchmarkSummary, origin: 'demo', notices };
  }
}
