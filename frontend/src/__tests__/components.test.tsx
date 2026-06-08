import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { RankingTable } from '../components/RankingTable';
import { StationTransparencyPanel } from '../components/StationTransparencyPanel';
import { MethodologyPanel } from '../components/MethodologyPanel';
import { demoBenchmarkSummary } from '../api/mockData';
import { buildRankings } from '../utils/benchmark';
import type { BenchmarkFilters } from '../types/weather';

const baseFilters: BenchmarkFilters = {
  cityId: 'all',
  sourceId: 'all',
  horizonDays: 'all',
  criterion: 'global',
};

describe('component rendering (5.7)', () => {
  // C1 — ranking table renders ranked sources with sample/coverage metadata.
  it('renders the ranking table with ranks and sample metadata', () => {
    const rows = buildRankings(demoBenchmarkSummary, baseFilters, 3);
    const html = renderToStaticMarkup(
      <RankingTable rows={rows} title="Classement général" description="Sources comparées" />,
    );

    expect(html).toContain('Classement général');
    expect(html).toContain(rows[0].source.name);
    expect(html).toContain('comparaisons');
    expect(html).toContain('#1');
  });

  // C1 bis — empty state must state that missing data is not invented.
  it('renders an explicit empty state for the ranking table', () => {
    const html = renderToStaticMarkup(
      <RankingTable rows={[]} title="Classement" description="" />,
    );
    expect(html).toContain('Aucun score disponible');
  });

  // C3 — station transparency: distance, completeness and warnings are visible.
  it('renders official station transparency with distance and warnings', () => {
    const html = renderToStaticMarkup(
      <StationTransparencyPanel summary={demoBenchmarkSummary} filters={baseFilters} />,
    );

    expect(html).toContain('Stations officielles de référence');
    expect(html).toContain('Distance');
    expect(html).toContain('Complétude');
    expect(html).toContain('km');
  });

  // C4 — methodology panel exposes weights, missing-data rules and limitations.
  it('renders methodology weights, rules and limitations', () => {
    const html = renderToStaticMarkup(
      <MethodologyPanel methodology={demoBenchmarkSummary.methodology} />,
    );

    expect(html).toContain('Pondération du score global');
    expect(html).toContain('Règles données manquantes');
    expect(html).toContain('Limites assumées');
    expect(html).toContain(demoBenchmarkSummary.methodology.limitations[0]);
  });
});
