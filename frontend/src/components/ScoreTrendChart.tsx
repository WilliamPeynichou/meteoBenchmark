import type { BenchmarkFilters, BenchmarkSummary, TrendPoint } from '../types/weather';
import { filterTrends, formatScore, getSource } from '../utils/benchmark';

interface ScoreTrendChartProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
}

const palette = ['#2563eb', '#16a34a', '#f97316', '#9333ea', '#dc2626', '#0891b2', '#64748b'];

function buildSeries(points: TrendPoint[]) {
  const dates = Array.from(new Set(points.map((point) => point.date))).sort();
  const sourceIds = Array.from(new Set(points.map((point) => point.sourceId))).sort();
  return { dates, sourceIds };
}

export function ScoreTrendChart({ summary, filters }: ScoreTrendChartProps) {
  const points = filterTrends(summary.trends, filters);
  const { dates, sourceIds } = buildSeries(points);
  const width = 760;
  const height = 280;
  const padding = 38;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;

  const xFor = (date: string) => {
    const index = Math.max(0, dates.indexOf(date));
    return padding + (dates.length <= 1 ? chartWidth / 2 : (index / (dates.length - 1)) * chartWidth);
  };
  const yFor = (score: number) => padding + (1 - score / 100) * chartHeight;

  return (
    <section className="panel trend-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Évolution</p>
          <h2>Évolution mensuelle du score</h2>
          <p>Les tendances permettent de détecter une dégradation de collecte ou une amélioration progressive.</p>
        </div>
      </div>
      {points.length === 0 ? (
        <p className="empty-state">Aucune série temporelle disponible pour ces filtres.</p>
      ) : (
        <>
          <div className="chart-scroll" role="img" aria-label="Graphique d’évolution des scores météo">
            <svg viewBox={`0 0 ${width} ${height}`} className="trend-chart">
              {[0, 25, 50, 75, 100].map((tick) => (
                <g key={tick}>
                  <line x1={padding} x2={width - padding} y1={yFor(tick)} y2={yFor(tick)} className="chart-grid-line" />
                  <text x={8} y={yFor(tick) + 4} className="chart-axis-label">
                    {tick}
                  </text>
                </g>
              ))}
              {dates.map((date) => (
                <text key={date} x={xFor(date)} y={height - 10} textAnchor="middle" className="chart-axis-label">
                  {new Date(date).toLocaleDateString('fr-FR', { month: 'short' })}
                </text>
              ))}
              {sourceIds.map((sourceId, sourceIndex) => {
                const seriesPoints = points
                  .filter((point) => point.sourceId === sourceId)
                  .sort((a, b) => a.date.localeCompare(b.date));
                const path = seriesPoints
                  .map((point, index) => `${index === 0 ? 'M' : 'L'} ${xFor(point.date)} ${yFor(point.score)}`)
                  .join(' ');
                return (
                  <g key={sourceId}>
                    <path d={path} fill="none" stroke={palette[sourceIndex % palette.length]} strokeWidth="3" strokeLinecap="round" />
                    {seriesPoints.map((point) => (
                      <circle key={`${sourceId}-${point.date}`} cx={xFor(point.date)} cy={yFor(point.score)} r="4" fill={palette[sourceIndex % palette.length]}>
                        <title>{`${getSource(summary, sourceId)?.name ?? sourceId} · ${point.date} · ${formatScore(point.score)}`}</title>
                      </circle>
                    ))}
                  </g>
                );
              })}
            </svg>
          </div>
          <div className="legend">
            {sourceIds.map((sourceId, index) => (
              <span key={sourceId}>
                <i style={{ background: palette[index % palette.length] }} />
                {getSource(summary, sourceId)?.shortName ?? sourceId}
              </span>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
