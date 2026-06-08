import { afterEach, describe, expect, it, vi } from 'vitest';
import { loadBenchmark, normalizeScore } from '../api/client';
import { demoBenchmarkSummary } from '../api/mockData';

function jsonResponse(body: unknown, ok = true, status = 200): Response {
  return { ok, status, json: async () => body } as unknown as Response;
}

const apiSummary = {
  generatedAt: '2026-06-08T10:00:00Z',
  period: { start: '2026-06-01', end: '2026-06-07' },
  cities: [
    {
      slug: 'paris',
      name: 'Paris',
      region: 'Île-de-France',
      latitude: 48.8566,
      longitude: 2.3522,
      referenceStation: { code: '07156', name: 'Paris-Montsouris', availableMetrics: ['temperature', 'rain'] },
    },
  ],
  sources: [{ code: 'meteofrance', name: 'Météo-France', supportedMetrics: ['temperature', 'rain'] }],
  scores: [
    {
      sourceCode: 'meteofrance',
      citySlug: 'paris',
      horizonDays: 1,
      criterion: 'global',
      score: 80,
      sampleCount: 40,
      coverageRate: 0.9,
      confidence: 'high',
      periodStart: '2026-06-01',
      periodEnd: '2026-06-07',
    },
  ],
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('loadBenchmark (F4/F5)', () => {
  // F4 — API available: the consolidated summary is used.
  it('returns API-origin data when the consolidated endpoint responds', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(apiSummary)));

    const result = await loadBenchmark();

    expect(result.origin).toBe('api');
    expect(result.summary.sources).toHaveLength(1);
    expect(result.summary.scores).toHaveLength(1);
    expect(result.summary.scores[0].sourceId).toBe('meteofrance');
  });

  // F5 — API down: graceful fallback to the demo dataset with a notice.
  it('falls back to the demo dataset when the API rejects', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => {
      throw new Error('network down');
    }));

    const result = await loadBenchmark();

    expect(result.origin).toBe('demo');
    expect(result.summary).toBe(demoBenchmarkSummary);
    expect(result.notices.length).toBeGreaterThan(0);
  });
});

describe('confidence consistency (risk #3)', () => {
  it('maps the confidence label to a monotonic bounded number', () => {
    const confidenceFor = (label: string) =>
      normalizeScore({ confidence: label, coverageRate: 0.5, sampleCount: 5, score: 50 }).confidence;

    const high = confidenceFor('high');
    const medium = confidenceFor('medium');
    const low = confidenceFor('low');

    expect(high).toBeGreaterThan(medium);
    expect(medium).toBeGreaterThan(low);
    expect(high).toBeLessThanOrEqual(1);
    expect(low).toBeGreaterThan(0);
  });

  it('clamps a numeric confidence passthrough into [0, 1]', () => {
    expect(normalizeScore({ confidence: 1.5, score: 1 }).confidence).toBe(1);
    expect(normalizeScore({ confidence: -0.4, score: 1 }).confidence).toBe(0);
  });
});
