import type { RankingRow } from '../types/weather';
import { formatPercent, formatScore, scoreStatusLabel } from '../utils/benchmark';
import { ScoreGauge } from './ScoreGauge';

interface RankingTableProps {
  rows: RankingRow[];
  title: string;
  description: string;
}

export function RankingTable({ rows, title, description }: RankingTableProps) {
  return (
    <section className="panel ranking-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Classement</p>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
      </div>
      {rows.length === 0 ? (
        <p className="empty-state">Aucun score disponible pour ces filtres. Les données absentes ne sont pas inventées.</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Rang</th>
                <th>Source météo</th>
                <th>Score</th>
                <th>Échantillon</th>
                <th>Couverture</th>
                <th>Confiance</th>
                <th>Données manquantes</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.source.id}>
                  <td>
                    <span className="rank-badge">#{row.rank}</span>
                  </td>
                  <td>
                    <strong>{row.source.name}</strong>
                    <span className="muted block">{row.source.accessMode} · {row.source.updateFrequency}</span>
                  </td>
                  <td className="score-cell">
                    <ScoreGauge score={row.score} compact label={`Score ${row.source.name}`} />
                    <strong>{formatScore(row.score)}</strong>
                  </td>
                  <td>{row.sampleSize} comparaisons</td>
                  <td>{formatPercent(row.coverage)}</td>
                  <td>
                    {formatPercent(row.confidence)}
                    <span className="muted block">{scoreStatusLabel(row.status)}</span>
                  </td>
                  <td>
                    {row.missingFields.length > 0 ? (
                      <ul className="inline-list">
                        {row.missingFields.map((field) => (
                          <li key={field}>{field}</li>
                        ))}
                      </ul>
                    ) : (
                      <span className="success-text">Aucun champ critique</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
