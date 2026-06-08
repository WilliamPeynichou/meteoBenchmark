export const HORIZONS = [1, 3, 5, 7, 10, 15] as const;

export type HorizonDays = (typeof HORIZONS)[number];

export const WEATHER_CRITERIA = [
  'global',
  'temperature',
  'rain',
  'wind',
  'conditions',
  'humidity',
  'pressure',
  'visibility',
  'uv',
  'cloud_cover',
] as const;

export type WeatherCriterion = (typeof WEATHER_CRITERIA)[number];

export type ComparisonStatus = 'complete' | 'partial' | 'missing_forecast' | 'missing_observation' | 'not_comparable';

export type ScoreStatus = 'complete' | 'partial' | 'insufficient';

export type ReliabilityLevel = 'high' | 'medium' | 'low';

export type AccessMode = 'api' | 'api-or-open-data' | 'open-api' | 'open-data' | 'connector-required' | 'api-key' | 'scraping' | 'demo';

export type ConditionCategory =
  | 'clear'
  | 'sunny'
  | 'partly_cloudy'
  | 'cloudy'
  | 'overcast'
  | 'fog'
  | 'light_rain'
  | 'rain'
  | 'heavy_rain'
  | 'storm'
  | 'thunderstorm'
  | 'snow'
  | 'mixed'
  | 'unknown';

export interface City {
  id: string;
  name: string;
  region: string;
  climateZone: string;
  latitude: number;
  longitude: number;
  altitudeM: number;
  population?: number;
  stationId: string;
}

export interface WeatherStation {
  id: string;
  name: string;
  officialId: string;
  provider: string;
  cityId: string;
  latitude: number;
  longitude: number;
  altitudeM: number;
  distanceKm: number;
  reliabilityLevel: ReliabilityLevel;
  dataCompletenessPct: number;
  measuredCriteria: WeatherCriterion[];
  missingCriteria: WeatherCriterion[];
  warnings: string[];
  lastObservationAt?: string;
}

export interface WeatherSource {
  id: string;
  name: string;
  shortName: string;
  type: 'official' | 'public' | 'private' | 'commercial' | 'model' | 'aggregator' | 'demo';
  website: string;
  accessMode: AccessMode;
  forecastHorizons: HorizonDays[];
  availableCriteria: WeatherCriterion[];
  legalNote: string;
  updateFrequency: string;
  description: string;
}

export interface ScoreRecord {
  id: string;
  sourceId: string;
  cityId: string;
  horizonDays: HorizonDays;
  criterion: WeatherCriterion;
  score: number;
  sampleSize: number;
  coverage: number;
  confidence: number;
  status: ScoreStatus;
  periodStart: string;
  periodEnd: string;
  missingFields: string[];
  updatedAt: string;
  temperatureMaeC?: number;
  tempMinMaeC?: number;
  tempMaxMaeC?: number;
  rainOccurrenceAccuracyPct?: number;
  rainVolumeMaeMm?: number;
  windSpeedMaeKmh?: number;
  gustMaeKmh?: number;
  conditionAccuracyPct?: number;
}

export interface TrendPoint {
  date: string;
  sourceId: string;
  cityId: string;
  horizonDays: HorizonDays;
  criterion: WeatherCriterion;
  score: number;
}

export interface ForecastComparison {
  id: string;
  targetDate: string;
  collectedAt: string;
  observedAt?: string;
  sourceId: string;
  cityId: string;
  horizonDays: HorizonDays;
  status: ComparisonStatus;
  conditionForecast?: ConditionCategory;
  conditionObserved?: ConditionCategory;
  tempMinForecastC?: number;
  tempMinObservedC?: number;
  tempMaxForecastC?: number;
  tempMaxObservedC?: number;
  rainForecastMm?: number;
  rainObservedMm?: number;
  rainProbabilityPct?: number;
  windForecastKmh?: number;
  windObservedKmh?: number;
  summary: string;
  missingFields: string[];
}

export interface MethodologyWeight {
  criterion: Exclude<WeatherCriterion, 'global'>;
  weight: number;
  description: string;
}

export interface Methodology {
  version: string;
  civilDayTimezone: string;
  horizons: HorizonDays[];
  weights: MethodologyWeight[];
  scoreScale: string;
  missingDataRules: string[];
  stationSelectionRules: string[];
  limitations: string[];
  generatedFrom: string;
}

export interface BenchmarkSummary {
  generatedAt: string;
  periodStart: string;
  periodEnd: string;
  cities: City[];
  stations: WeatherStation[];
  sources: WeatherSource[];
  scores: ScoreRecord[];
  trends: TrendPoint[];
  comparisons: ForecastComparison[];
  methodology: Methodology;
}

export interface BenchmarkFilters {
  cityId: 'all' | string;
  sourceId: 'all' | string;
  horizonDays: 'all' | HorizonDays;
  criterion: WeatherCriterion;
}

export interface RankingRow {
  source: WeatherSource;
  score: number;
  rank: number;
  sampleSize: number;
  coverage: number;
  confidence: number;
  status: ScoreStatus;
  missingFields: string[];
  recordCount: number;
}
