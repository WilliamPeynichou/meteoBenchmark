import type { BenchmarkFilters, BenchmarkSummary } from '../types/weather';
import { formatPercent } from '../utils/benchmark';

interface SourceDetailCardsProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

export function SourceDetailCards({ summary, filters }: SourceDetailCardsProps) {
  const sources = filters.sourceId === 'all' ? summary.sources : summary.sources.filter((source) => source.id === filters.sourceId);

  return (
    <section className="panel source-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Sources comparées</p>
          <h2>Accès, couverture et limites légales</h2>
          <p>Les connecteurs doivent utiliser une API ou un accès autorisé ; le scraping non validé est évité.</p>
        </div>
      </div>
      <div className="source-grid">
        {sources.map((source) => {
          const sourceScores = summary.scores.filter((score) => score.sourceId === source.id);
          const averageCoverage =
            sourceScores.length > 0 ? sourceScores.reduce((total, score) => total + score.coverage, 0) / sourceScores.length : 0;
          return (
            <article key={source.id} className="source-card">
              <div className="source-card-header">
                <h3>{source.name}</h3>
                <span>{source.accessMode}</span>
              </div>
              <p>{source.description}</p>
              <dl>
                <div>
                  <dt>Horizons</dt>
                  <dd>{source.forecastHorizons.map((horizon) => `J-${horizon}`).join(', ')}</dd>
                </div>
                <div>
                  <dt>Couverture moyenne</dt>
                  <dd>{formatPercent(averageCoverage)}</dd>
                </div>
                <div>
                  <dt>Site</dt>
                  <dd>
                    {source.website ? (
                      <a href={source.website} target="_blank" rel="noreferrer">
                        {new URL(source.website).hostname}
                      </a>
                    ) : (
                      '—'
                    )}
                  </dd>
                </div>
              </dl>
              <p className="legal-note">{source.legalNote}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
}
