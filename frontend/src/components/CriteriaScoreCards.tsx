import type { BenchmarkFilters, BenchmarkSummary, WeatherCriterion } from '../types/weather';
import { averageScoreFor, criterionDescriptions, criterionLabels, formatScore } from '../utils/benchmark';

interface CriteriaScoreCardsProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

const criteria: WeatherCriterion[] = ['temperature', 'rain', 'wind', 'conditions'];

export function CriteriaScoreCards({ summary, filters }: CriteriaScoreCardsProps) {
  return (
    <section className="panel criteria-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Critères météo</p>
          <h2>Score par type de météo</h2>
          <p>Le score global est pondéré ; chaque critère reste consultable pour éviter un classement trop simpliste.</p>
        </div>
      </div>
      <div className="criteria-grid">
        {criteria.map((criterion) => {
          const score = averageScoreFor(summary, { ...filters, criterion });
          return (
            <article key={criterion} className="criterion-card">
              <div className="criterion-card-score">{score === undefined ? '—' : formatScore(score, 1)}</div>
              <h3>{criterionLabels[criterion]}</h3>
              <p>{criterionDescriptions[criterion]}</p>
              <div className="mini-progress" aria-hidden="true">
                <span style={{ width: `${score ?? 0}%` }} />
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
