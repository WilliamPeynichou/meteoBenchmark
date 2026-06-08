import { describe, expect, it } from 'vitest';
import { normalizeCity, normalizeComparison, normalizeScore, normalizeSource, normalizeStation } from '../api/client';

describe('api normalization', () => {
  it('normalizes documented API city and nested station fields', () => {
    const city = normalizeCity({
      id: 1,
      slug: 'paris',
      name: 'Paris',
      region: 'Île-de-France',
      climateType: 'urban-oceanic',
      latitude: 48.8566,
      longitude: 2.3522,
      altitudeM: 35,
      referenceStation: { code: '07156', name: 'Paris-Montsouris' },
    });

    expect(city.id).toBe('paris');
    expect(city.stationId).toBe('07156');

    const station = normalizeStation(
      {
        code: '07156',
        name: 'Paris-Montsouris',
        network: 'Météo-France',
        distanceKm: 4.3,
        reliabilityLevel: 'high',
        availableMetrics: ['temperature', 'rain', 'wind', 'conditions'],
      },
      { slug: 'paris' },
    );

    expect(station.id).toBe('07156');
    expect(station.cityId).toBe('paris');
    expect(station.measuredCriteria).toContain('temperature');
  });

  it('normalizes documented score aggregate fields', () => {
    const score = normalizeScore({
      sourceCode: 'meteofrance',
      citySlug: 'brest',
      horizonDays: 7,
      criterion: 'rain',
      score: 72.8,
      sampleCount: 34,
      coverageRate: 0.81,
      confidence: 'medium',
      computedAt: '2026-06-08T01:30:00Z',
    });

    expect(score.sourceId).toBe('meteofrance');
    expect(score.cityId).toBe('brest');
    expect(score.sampleSize).toBe(34);
    expect(score.coverage).toBe(0.81);
    expect(score.confidence).toBeCloseTo(0.7);
    expect(score.status).toBe('partial');
  });

  it('normalizes sources and detailed comparisons from API naming', () => {
    const source = normalizeSource({
      code: 'openmeteo',
      name: 'Open-Meteo',
      type: 'aggregator',
      accessMode: 'open-api',
      websiteUrl: 'https://open-meteo.com',
      supportsHorizons: [1, 3, 5, 7, 10, 15],
      supportedMetrics: ['temperature', 'rain', 'wind', 'conditions'],
    });
    expect(source.id).toBe('openmeteo');
    expect(source.availableCriteria).toContain('global');

    const comparison = normalizeComparison({
      sourceCode: 'openmeteo',
      citySlug: 'lille',
      targetDate: '2026-06-07',
      horizonDays: 3,
      availabilityStatus: 'available',
      tempMinForecastC: 11,
      tempMinObservedC: 10,
      conditionForecast: 'cloudy',
      conditionObserved: 'rain',
    });
    expect(comparison.status).toBe('complete');
    expect(comparison.conditionObserved).toBe('rain');
  });
});
