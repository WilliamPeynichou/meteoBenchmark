import type { BenchmarkFilters, BenchmarkSummary, WeatherStation } from '../types/weather';
import { criterionLabels, formatPercent, getCity, stationRiskLevel } from '../utils/benchmark';

interface StationTransparencyPanelProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

function stationCards(summary: BenchmarkSummary, filters: BenchmarkFilters): WeatherStation[] {
  if (filters.cityId !== 'all') {
    return summary.stations.filter((station) => station.cityId === filters.cityId || getCity(summary, filters.cityId)?.stationId === station.id);
  }
  return summary.stations;
}

export function StationTransparencyPanel({ summary, filters }: StationTransparencyPanelProps) {
  const stations = stationCards(summary, filters).slice(0, filters.cityId === 'all' ? 6 : 2);

  return (
    <section className="panel station-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Source de vérité météo réelle</p>
          <h2>Stations officielles de référence</h2>
          <p>La météo observée provient de la station officielle associée à chaque ville, avec ses limites affichées.</p>
        </div>
      </div>
      <div className="station-grid">
        {stations.map((station) => {
          const city = getCity(summary, station.cityId);
          const risk = stationRiskLevel(station);
          return (
            <article className="station-card" key={station.id}>
              <div className="station-card-header">
                <div>
                  <h3>{city?.name ?? station.cityId}</h3>
                  <p>{station.name} · {station.provider}</p>
                </div>
                <span className={`risk-pill ${risk.className}`}>{risk.label}</span>
              </div>
              <dl className="station-metrics">
                <div>
                  <dt>Distance</dt>
                  <dd>{station.distanceKm.toLocaleString('fr-FR')} km</dd>
                </div>
                <div>
                  <dt>Altitude station</dt>
                  <dd>{station.altitudeM} m</dd>
                </div>
                <div>
                  <dt>Complétude</dt>
                  <dd>{formatPercent(station.dataCompletenessPct)}</dd>
                </div>
              </dl>
              <div className="tag-list" aria-label="Critères mesurés">
                {station.measuredCriteria.map((criterion) => (
                  <span key={criterion}>{criterionLabels[criterion]}</span>
                ))}
              </div>
              {station.warnings.length > 0 ? (
                <ul className="warning-list">
                  {station.warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              ) : (
                <p className="success-text">Aucun avertissement station majeur.</p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
