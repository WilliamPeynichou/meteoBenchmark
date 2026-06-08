import { describe, expect, it } from 'vitest';
import { demoBenchmarkSummary } from '../api/mockData';
import { buildRankings, filterScores, stationRiskLevel } from '../utils/benchmark';
import type { BenchmarkFilters } from '../types/weather';

const baseFilters: BenchmarkFilters = {
  cityId: 'all',
  sourceId: 'all',
  horizonDays: 'all',
  criterion: 'global',
};

describe('benchmark utilities', () => {
  it('builds a ranked list sorted by score with sample metadata', () => {
    const rows = buildRankings(demoBenchmarkSummary, baseFilters, 3);

    expect(rows).toHaveLength(3);
    expect(rows[0].rank).toBe(1);
    expect(rows[0].score).toBeGreaterThanOrEqual(rows[1].score);
    expect(rows[0].sampleSize).toBeGreaterThan(0);
    expect(rows[0].coverage).toBeGreaterThan(0);
  });

  it('filters scores by city, source, horizon and criterion without mixing criteria', () => {
    const records = filterScores(demoBenchmarkSummary.scores, {
      cityId: 'brest',
      sourceId: 'meteofrance',
      horizonDays: 7,
      criterion: 'rain',
    });

    expect(records.length).toBe(1);
    expect(records[0]).toMatchObject({
      cityId: 'brest',
      sourceId: 'meteofrance',
      horizonDays: 7,
      criterion: 'rain',
    });
  });

  it('marks distant or medium-reliability stations as interpret-with-caution', () => {
    const grenoble = demoBenchmarkSummary.stations.find((station) => station.cityId === 'grenoble');
    expect(grenoble).toBeDefined();
    expect(stationRiskLevel(grenoble!).className).toBe('risk-high');
  });
});
