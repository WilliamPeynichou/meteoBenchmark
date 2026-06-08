import type { BenchmarkFilters, BenchmarkSummary, ForecastComparison } from '../types/weather';
import {
  comparisonAbsoluteError,
  conditionLabel,
  filterComparisons,
  getCity,
  getSource,
  horizonLabel,
  formatScore,
} from '../utils/benchmark';

interface ComparisonTableProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

function formatDelta(forecast?: number, observed?: number, unit = ''): string {
  if (forecast === undefined || observed === undefined) return '—';
  const delta = forecast - observed;
  const sign = delta > 0 ? '+' : '';
  return `${sign}${formatScore(delta, 1)}${unit}`;
}

function rowLabel(comparison: ForecastComparison, summary: BenchmarkSummary): string {
  const city = getCity(summary, comparison.cityId)?.name ?? comparison.cityId;
  const source = getSource(summary, comparison.sourceId)?.shortName ?? comparison.sourceId;
  return `${source} · ${city} · ${horizonLabel(comparison.horizonDays)}`;
}

export function ComparisonTable({ summary, filters }: ComparisonTableProps) {
  const comparisons = filterComparisons(summary.comparisons, filters).slice(0, 14);

  return (
    <section className="panel comparison-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Écarts prévision / réalité</p>
          <h2>Dernières comparaisons détaillées</h2>
          <p>Chaque ligne compare une prévision conservée à son horizon avec l’observation de la station officielle.</p>
        </div>
      </div>
      {comparisons.length === 0 ? (
        <p className="empty-state">Aucune comparaison détaillée disponible pour ces filtres.</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Prévision</th>
                <th>Date cible</th>
                <th>Temp. min</th>
                <th>Temp. max</th>
                <th>Pluie</th>
                <th>Vent</th>
                <th>Conditions</th>
                <th>Statut</th>
              </tr>
            </thead>
            <tbody>
              {comparisons.map((comparison) => {
                const error = comparisonAbsoluteError(comparison);
                return (
                  <tr key={comparison.id}>
                    <td>
                      <strong>{rowLabel(comparison, summary)}</strong>
                      <span className="muted block">Collectée {comparison.collectedAt ? new Date(comparison.collectedAt).toLocaleDateString('fr-FR') : '—'}</span>
                    </td>
                    <td>{new Date(comparison.targetDate).toLocaleDateString('fr-FR')}</td>
                    <td>
                      {formatDelta(comparison.tempMinForecastC, comparison.tempMinObservedC, '°C')}
                      <span className="muted block">obs. {comparison.tempMinObservedC ?? '—'}°C</span>
                    </td>
                    <td>
                      {formatDelta(comparison.tempMaxForecastC, comparison.tempMaxObservedC, '°C')}
                      <span className="muted block">obs. {comparison.tempMaxObservedC ?? '—'}°C</span>
                    </td>
                    <td>
                      {formatDelta(comparison.rainForecastMm, comparison.rainObservedMm, ' mm')}
                      <span className="muted block">proba {comparison.rainProbabilityPct ?? '—'}%</span>
                    </td>
                    <td>
                      {formatDelta(comparison.windForecastKmh, comparison.windObservedKmh, ' km/h')}
                      <span className="muted block">obs. {comparison.windObservedKmh ?? '—'} km/h</span>
                    </td>
                    <td>
                      {conditionLabel(comparison.conditionForecast)}
                      <span className="muted block">réel {conditionLabel(comparison.conditionObserved)}</span>
                    </td>
                    <td>
                      <span className={`status-pill status-${comparison.status}`}>{comparison.status}</span>
                      <span className="muted block">écart moyen {error === undefined ? '—' : formatScore(error, 1)}</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
