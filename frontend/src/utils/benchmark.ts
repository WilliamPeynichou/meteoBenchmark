import type {
  BenchmarkFilters,
  BenchmarkSummary,
  City,
  ForecastComparison,
  HorizonDays,
  Methodology,
  RankingRow,
  ScoreRecord,
  ScoreStatus,
  TrendPoint,
  WeatherCriterion,
  WeatherSource,
  WeatherStation,
} from '../types/weather';

export const CORE_CRITERIA: WeatherCriterion[] = ['global', 'temperature', 'rain', 'wind', 'conditions'];

export const criterionLabels: Record<WeatherCriterion, string> = {
  global: 'Score global',
  temperature: 'Température',
  rain: 'Pluie',
  wind: 'Vent',
  conditions: 'Conditions',
  humidity: 'Humidité',
  pressure: 'Pression',
  visibility: 'Visibilité',
  uv: 'Indice UV',
  cloud_cover: 'Nébulosité',
};

export const criterionDescriptions: Record<WeatherCriterion, string> = {
  global: 'Synthèse pondérée des critères disponibles sans inventer les données manquantes.',
  temperature: 'Écart entre températures prévues et observées : min, max, moyenne si disponible.',
  rain: 'Occurrence de pluie et proximité de la quantité prévue avec la quantité observée.',
  wind: 'Écart sur vent moyen, rafales et direction si la station les mesure.',
  conditions: 'Correspondance des pictogrammes harmonisés : soleil, nuages, pluie, orage, neige…',
  humidity: 'Critère enrichi comparé uniquement lorsque la source et la station le fournissent.',
  pressure: 'Critère enrichi de pression atmosphérique, exclu si absent de la station officielle.',
  visibility: 'Critère enrichi de visibilité, utile mais non obligatoire dans le score cœur.',
  uv: 'Critère enrichi d’indice UV, souvent saisonnier et dépendant de la disponibilité source.',
  cloud_cover: 'Critère enrichi de couverture nuageuse, complémentaire au pictogramme conditions.',
};

export const criterionCssClass: Record<WeatherCriterion, string> = {
  global: 'criterion-global',
  temperature: 'criterion-temperature',
  rain: 'criterion-rain',
  wind: 'criterion-wind',
  conditions: 'criterion-conditions',
  humidity: 'criterion-humidity',
  pressure: 'criterion-pressure',
  visibility: 'criterion-visibility',
  uv: 'criterion-uv',
  cloud_cover: 'criterion-cloud-cover',
};

export function conditionLabel(condition: string | undefined): string {
  const labels: Record<string, string> = {
    clear: 'Ensoleillé',
    sunny: 'Ensoleillé',
    partly_cloudy: 'Peu nuageux',
    cloudy: 'Nuageux',
    overcast: 'Couvert',
    fog: 'Brouillard',
    light_rain: 'Pluie faible',
    rain: 'Pluie',
    heavy_rain: 'Forte pluie',
    storm: 'Orage',
    thunderstorm: 'Orage',
    snow: 'Neige',
    mixed: 'Mixte',
    unknown: 'Inconnu',
  };
  if (!condition) return '—';
  return labels[condition] ?? condition;
}

export function horizonLabel(horizon: HorizonDays | 'all'): string {
  return horizon === 'all' ? 'Tous horizons' : `J-${horizon}`;
}

export function formatPercent(value: number, digits = 0): string {
  return `${Math.round(value * 100 * 10 ** digits) / 10 ** digits} %`;
}

export function formatScore(value: number | undefined, digits = 1): string {
  if (value === undefined || Number.isNaN(value)) return '—';
  return value.toLocaleString('fr-FR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function clampScore(value: number): number {
  if (Number.isNaN(value)) return 0;
  return Math.max(0, Math.min(100, value));
}

export function scoreStatusLabel(status: ScoreStatus): string {
  if (status === 'complete') return 'Complet';
  if (status === 'partial') return 'Partiel';
  return 'Insuffisant';
}

export function scoreBand(score: number): { label: string; className: string } {
  if (score >= 85) return { label: 'Excellent', className: 'score-excellent' };
  if (score >= 75) return { label: 'Solide', className: 'score-good' };
  if (score >= 60) return { label: 'À surveiller', className: 'score-medium' };
  return { label: 'Faible', className: 'score-low' };
}

export function getCity(summary: BenchmarkSummary, cityId: string): City | undefined {
  return summary.cities.find((city) => city.id === cityId);
}

export function getSource(summary: BenchmarkSummary, sourceId: string): WeatherSource | undefined {
  return summary.sources.find((source) => source.id === sourceId);
}

export function getStationForCity(summary: BenchmarkSummary, cityId: string): WeatherStation | undefined {
  const city = getCity(summary, cityId);
  if (city) {
    const byCityReference = summary.stations.find((station) => station.id === city.stationId);
    if (byCityReference) return byCityReference;
  }
  return summary.stations.find((station) => station.cityId === cityId);
}

export function uniqueSortedRegions(cities: City[]): string[] {
  return Array.from(new Set(cities.map((city) => city.region))).sort((a, b) => a.localeCompare(b, 'fr'));
}

export function filterScores(scores: ScoreRecord[], filters: BenchmarkFilters): ScoreRecord[] {
  return scores.filter((score) => {
    if (filters.cityId !== 'all' && score.cityId !== filters.cityId) return false;
    if (filters.sourceId !== 'all' && score.sourceId !== filters.sourceId) return false;
    if (filters.horizonDays !== 'all' && score.horizonDays !== filters.horizonDays) return false;
    if (filters.criterion !== 'global' && score.criterion !== filters.criterion) return false;
    if (filters.criterion === 'global' && score.criterion !== 'global') return false;
    return true;
  });
}

function combineStatus(statuses: ScoreStatus[]): ScoreStatus {
  if (statuses.includes('insufficient')) return 'insufficient';
  if (statuses.includes('partial')) return 'partial';
  return 'complete';
}

export function buildRankings(
  summary: BenchmarkSummary,
  filters: BenchmarkFilters,
  limit = summary.sources.length,
): RankingRow[] {
  const records = filterScores(summary.scores, filters);
  const rows = summary.sources
    .map((source) => {
      const sourceRecords = records.filter((record) => record.sourceId === source.id);
      if (sourceRecords.length === 0) return undefined;
      const weightedSample = sourceRecords.reduce((total, record) => total + Math.max(record.sampleSize, 1), 0);
      const score =
        sourceRecords.reduce((total, record) => total + record.score * Math.max(record.sampleSize, 1), 0) /
        weightedSample;
      const sampleSize = sourceRecords.reduce((total, record) => total + record.sampleSize, 0);
      const coverage = sourceRecords.reduce((total, record) => total + record.coverage, 0) / sourceRecords.length;
      const confidence = sourceRecords.reduce((total, record) => total + record.confidence, 0) / sourceRecords.length;
      const status = combineStatus(sourceRecords.map((record) => record.status));
      const missingFields = Array.from(new Set(sourceRecords.flatMap((record) => record.missingFields))).slice(0, 5);

      return {
        source,
        score: clampScore(score),
        rank: 0,
        sampleSize,
        coverage,
        confidence,
        status,
        missingFields,
        recordCount: sourceRecords.length,
      } satisfies RankingRow;
    })
    .filter((row): row is RankingRow => Boolean(row))
    .sort((a, b) => b.score - a.score)
    .slice(0, limit);

  return rows.map((row, index) => ({ ...row, rank: index + 1 }));
}

export function averageScore(records: ScoreRecord[]): number | undefined {
  if (records.length === 0) return undefined;
  const sampleTotal = records.reduce((total, record) => total + Math.max(record.sampleSize, 1), 0);
  return clampScore(records.reduce((total, record) => total + record.score * Math.max(record.sampleSize, 1), 0) / sampleTotal);
}

export function averageScoreFor(
  summary: BenchmarkSummary,
  filters: Partial<BenchmarkFilters> & { criterion: WeatherCriterion },
): number | undefined {
  return averageScore(
    summary.scores.filter((record) => {
      if (filters.cityId && filters.cityId !== 'all' && record.cityId !== filters.cityId) return false;
      if (filters.sourceId && filters.sourceId !== 'all' && record.sourceId !== filters.sourceId) return false;
      if (filters.horizonDays && filters.horizonDays !== 'all' && record.horizonDays !== filters.horizonDays) return false;
      if (record.criterion !== filters.criterion) return false;
      return true;
    }),
  );
}

export function comparisonAbsoluteError(comparison: ForecastComparison): number | undefined {
  const errors: number[] = [];
  if (comparison.tempMinForecastC !== undefined && comparison.tempMinObservedC !== undefined) {
    errors.push(Math.abs(comparison.tempMinForecastC - comparison.tempMinObservedC));
  }
  if (comparison.tempMaxForecastC !== undefined && comparison.tempMaxObservedC !== undefined) {
    errors.push(Math.abs(comparison.tempMaxForecastC - comparison.tempMaxObservedC));
  }
  if (comparison.rainForecastMm !== undefined && comparison.rainObservedMm !== undefined) {
    errors.push(Math.abs(comparison.rainForecastMm - comparison.rainObservedMm));
  }
  if (comparison.windForecastKmh !== undefined && comparison.windObservedKmh !== undefined) {
    errors.push(Math.abs(comparison.windForecastKmh - comparison.windObservedKmh));
  }
  if (errors.length === 0) return undefined;
  return errors.reduce((total, error) => total + error, 0) / errors.length;
}

export function filterComparisons(comparisons: ForecastComparison[], filters: BenchmarkFilters): ForecastComparison[] {
  return comparisons.filter((comparison) => {
    if (filters.cityId !== 'all' && comparison.cityId !== filters.cityId) return false;
    if (filters.sourceId !== 'all' && comparison.sourceId !== filters.sourceId) return false;
    if (filters.horizonDays !== 'all' && comparison.horizonDays !== filters.horizonDays) return false;
    return true;
  });
}

export function filterTrends(trends: TrendPoint[], filters: BenchmarkFilters): TrendPoint[] {
  return trends.filter((point) => {
    if (filters.cityId !== 'all' && point.cityId !== filters.cityId) return false;
    if (filters.sourceId !== 'all' && point.sourceId !== filters.sourceId) return false;
    if (filters.horizonDays !== 'all' && point.horizonDays !== filters.horizonDays) return false;
    if (point.criterion !== filters.criterion) return false;
    return true;
  });
}

export function stationRiskLevel(station: WeatherStation): { label: string; className: string } {
  if (station.distanceKm > 25 || station.reliabilityLevel === 'low' || station.dataCompletenessPct < 0.65) {
    return { label: 'Risque élevé', className: 'risk-high' };
  }
  if (station.distanceKm > 12 || station.reliabilityLevel === 'medium' || station.dataCompletenessPct < 0.85) {
    return { label: 'À interpréter', className: 'risk-medium' };
  }
  return { label: 'Référence fiable', className: 'risk-low' };
}

export function buildMethodologyText(methodology: Methodology): string {
  return `Score ${methodology.version}, journée civile ${methodology.civilDayTimezone}, horizons ${methodology.horizons
    .map((horizon) => `J-${horizon}`)
    .join(', ')}.`;
}
