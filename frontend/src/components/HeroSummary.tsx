import type { BenchmarkSummary } from '../types/weather';
import { buildRankings, formatScore, uniqueSortedRegions } from '../utils/benchmark';
import { ScoreGauge } from './ScoreGauge';

interface HeroSummaryProps {
  summary: BenchmarkSummary;
  origin: 'api' | 'demo';
  loading: boolean;
  notices: string[];
  onRefresh: () => void;
}

export function HeroSummary({ summary, origin, loading, notices, onRefresh }: HeroSummaryProps) {
  const leader = buildRankings(
    summary,
    { cityId: 'all', sourceId: 'all', horizonDays: 'all', criterion: 'global' },
    1,
  )[0];
  const regions = uniqueSortedRegions(summary.cities);

  return (
    <header className="hero">
      <nav className="topbar" aria-label="Navigation principale">
        <strong>Benchmark météo France</strong>
        <a href="#methodologie">Méthode</a>
      </nav>
      <div className="hero-grid">
        <div>
          <p className="eyebrow">Prévisions vs observations officielles</p>
          <h1>Quel site météo est le plus fiable, selon la ville, le critère et l’horizon&nbsp;?</h1>
          <p className="hero-lead">
            L’application conserve les prévisions à J-15, J-10, J-7, J-5, J-3 et J-1, puis les compare à la journée civile observée
            par la station officielle la plus proche.
          </p>
          <div className="hero-actions">
            <button type="button" onClick={onRefresh} disabled={loading}>
              {loading ? 'Chargement…' : 'Rafraîchir les données'}
            </button>
            <span className={`data-origin data-origin-${origin}`}>{origin === 'api' ? 'Données API' : 'Données démo'}</span>
          </div>
          {notices.length > 0 && (
            <div className="notice-box" role="status">
              {notices.map((notice) => (
                <p key={notice}>{notice}</p>
              ))}
            </div>
          )}
        </div>
        <aside className="leader-card" aria-label="Meilleur score global">
          <span className="eyebrow">Leader national</span>
          {leader ? (
            <>
              <ScoreGauge score={leader.score} />
              <h2>{leader.source.name}</h2>
              <p>{formatScore(leader.score)} / 100 · {leader.sampleSize} comparaisons</p>
            </>
          ) : (
            <p>Aucun leader calculable.</p>
          )}
        </aside>
      </div>
      <div className="hero-stats" aria-label="Résumé des données">
        <div>
          <strong>{summary.sources.length}</strong>
          <span>sources météo</span>
        </div>
        <div>
          <strong>{summary.cities.length}</strong>
          <span>villes suivies</span>
        </div>
        <div>
          <strong>{regions.length}</strong>
          <span>régions</span>
        </div>
        <div>
          <strong>{summary.scores.length}</strong>
          <span>scores agrégés</span>
        </div>
        <div>
          <strong>{summary.comparisons.length}</strong>
          <span>écarts détaillés</span>
        </div>
      </div>
    </header>
  );
}
