import type { BenchmarkFilters, BenchmarkSummary, HorizonDays } from '../types/weather';
import { HORIZONS } from '../types/weather';
import { buildRankings, formatPercent, formatScore, horizonLabel } from '../utils/benchmark';

interface HorizonRankingGridProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

export function HorizonRankingGrid({ summary, filters }: HorizonRankingGridProps) {
  const horizonsToDisplay: HorizonDays[] = filters.horizonDays === 'all' ? [...HORIZONS] : [filters.horizonDays];

  return (
    <section className="panel horizon-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Performance par délai</p>
          <h2>Classements par horizon</h2>
          <p>Un site peut être excellent à J-1 et beaucoup moins fiable à J-15 : les classements restent séparés.</p>
        </div>
      </div>
      <div className="horizon-grid">
        {horizonsToDisplay.map((horizon) => {
          const rows = buildRankings(summary, { ...filters, horizonDays: horizon }, 3);
          const leader = rows[0];
          return (
            <article key={horizon} className="horizon-card">
              <div className="horizon-card-header">
                <span className="horizon-pill">{horizonLabel(horizon)}</span>
                {leader ? <strong>{formatScore(leader.score, 0)}/100</strong> : <strong>—</strong>}
              </div>
              {leader ? (
                <>
                  <h3>{leader.source.name}</h3>
                  <p>{leader.sampleSize} comparaisons · couverture {formatPercent(leader.coverage)}</p>
                  <ol>
                    {rows.map((row) => (
                      <li key={row.source.id}>
                        <span>{row.rank}. {row.source.shortName}</span>
                        <strong>{formatScore(row.score, 1)}</strong>
                      </li>
                    ))}
                  </ol>
                </>
              ) : (
                <p className="muted">Pas encore assez de données pour cet horizon.</p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
