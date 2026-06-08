import { useMemo, useState } from 'react';
import { useBenchmarkData } from './hooks/useBenchmarkData';
import type { BenchmarkFilters } from './types/weather';
import { buildRankings, criterionLabels, horizonLabel } from './utils/benchmark';
import { BenchmarkFiltersPanel } from './components/BenchmarkFilters';
import { CityDetailPanel } from './components/CityDetailPanel';
import { ComparisonTable } from './components/ComparisonTable';
import { CriteriaScoreCards } from './components/CriteriaScoreCards';
import { HeroSummary } from './components/HeroSummary';
import { HorizonRankingGrid } from './components/HorizonRankingGrid';
import { MethodologyPanel } from './components/MethodologyPanel';
import { RankingTable } from './components/RankingTable';
import { ScoreTrendChart } from './components/ScoreTrendChart';
import { SourceDetailCards } from './components/SourceDetailCards';
import { StationTransparencyPanel } from './components/StationTransparencyPanel';

const initialFilters: BenchmarkFilters = {
  cityId: 'all',
  sourceId: 'all',
  horizonDays: 'all',
  criterion: 'global',
};

export function App() {
  const { summary, origin, loading, error, notices, refresh } = useBenchmarkData();
  const [filters, setFilters] = useState<BenchmarkFilters>(initialFilters);

  const rankingRows = useMemo(() => buildRankings(summary, filters, summary.sources.length), [summary, filters]);
  const contextDescription = [
    filters.cityId === 'all' ? 'France entière' : summary.cities.find((city) => city.id === filters.cityId)?.name,
    filters.horizonDays === 'all' ? 'tous horizons' : horizonLabel(filters.horizonDays),
    criterionLabels[filters.criterion],
  ]
    .filter(Boolean)
    .join(' · ');

  return (
    <div className="app-shell">
      <HeroSummary summary={summary} origin={origin} loading={loading} notices={notices} onRefresh={refresh} />
      <main>
        {error && <p className="error-banner">{error}</p>}
        <BenchmarkFiltersPanel summary={summary} filters={filters} onChange={setFilters} />
        <RankingTable
          rows={rankingRows}
          title="Classement général des sources météo"
          description={`Score ${contextDescription}, avec échantillon, couverture et données manquantes.`}
        />
        <HorizonRankingGrid summary={summary} filters={filters} />
        <CriteriaScoreCards summary={summary} filters={filters} />
        <ScoreTrendChart summary={summary} filters={filters} />
        <ComparisonTable summary={summary} filters={filters} />
        <CityDetailPanel summary={summary} filters={filters} />
        <StationTransparencyPanel summary={summary} filters={filters} />
        <SourceDetailCards summary={summary} filters={filters} />
        <MethodologyPanel methodology={summary.methodology} />
      </main>
    </div>
  );
}

export default App;
