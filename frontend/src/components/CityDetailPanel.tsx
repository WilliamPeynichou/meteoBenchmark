import type { BenchmarkFilters, BenchmarkSummary } from '../types/weather';
import { averageScoreFor, formatScore, getCity, getStationForCity, stationRiskLevel } from '../utils/benchmark';

interface CityDetailPanelProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

export function CityDetailPanel({ summary, filters }: CityDetailPanelProps) {
  const cities = filters.cityId === 'all' ? summary.cities.slice(0, 6) : summary.cities.filter((city) => city.id === filters.cityId);

  return (
    <section className="panel city-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Fiabilité locale</p>
          <h2>Fiches villes</h2>
          <p>La fiabilité météo dépend fortement du relief, de la côte, du climat régional et de la station retenue.</p>
        </div>
      </div>
      <div className="city-grid">
        {cities.map((city) => {
          const station = getStationForCity(summary, city.id);
          const risk = station ? stationRiskLevel(station) : undefined;
          const globalScore = averageScoreFor(summary, { cityId: city.id, sourceId: filters.sourceId, horizonDays: filters.horizonDays, criterion: 'global' });
          return (
            <article key={city.id} className="city-card">
              <div className="city-card-header">
                <div>
                  <h3>{city.name}</h3>
                  <p>{city.region} · {city.climateZone}</p>
                </div>
                <strong>{globalScore === undefined ? '—' : formatScore(globalScore, 0)}</strong>
              </div>
              <dl>
                <div>
                  <dt>Altitude ville</dt>
                  <dd>{city.altitudeM} m</dd>
                </div>
                <div>
                  <dt>Station officielle</dt>
                  <dd>{station?.name ?? '—'}</dd>
                </div>
                <div>
                  <dt>Distance station</dt>
                  <dd>{station ? `${station.distanceKm.toLocaleString('fr-FR')} km` : '—'}</dd>
                </div>
              </dl>
              {risk && <span className={`risk-pill ${risk.className}`}>{risk.label}</span>}
            </article>
          );
        })}
      </div>
    </section>
  );
}
