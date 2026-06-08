import type { BenchmarkFilters, BenchmarkSummary, HorizonDays, WeatherCriterion } from '../types/weather';
import { HORIZONS } from '../types/weather';
import { criterionLabels, horizonLabel } from '../utils/benchmark';

interface BenchmarkFiltersProps {
  summary: BenchmarkSummary;
  filters: BenchmarkFilters;
  onChange: (filters: BenchmarkFilters) => void;
}

const selectableCriteria: WeatherCriterion[] = ['global', 'temperature', 'rain', 'wind', 'conditions'];

export function BenchmarkFiltersPanel({ summary, filters, onChange }: BenchmarkFiltersProps) {
  const update = <K extends keyof BenchmarkFilters>(key: K, value: BenchmarkFilters[K]) => {
    onChange({ ...filters, [key]: value });
  };

  return (
    <section className="panel filter-panel" aria-label="Filtres du benchmark">
      <div>
        <p className="eyebrow">Comparer selon le contexte</p>
        <h2>Filtres de benchmark</h2>
      </div>
      <div className="filter-grid">
        <label>
          Ville
          <select value={filters.cityId} onChange={(event) => update('cityId', event.target.value)}>
            <option value="all">Toutes les villes</option>
            {summary.cities.map((city) => (
              <option key={city.id} value={city.id}>
                {city.name} — {city.region}
              </option>
            ))}
          </select>
        </label>
        <label>
          Source
          <select value={filters.sourceId} onChange={(event) => update('sourceId', event.target.value)}>
            <option value="all">Toutes les sources</option>
            {summary.sources.map((source) => (
              <option key={source.id} value={source.id}>
                {source.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Horizon
          <select
            value={filters.horizonDays}
            onChange={(event) =>
              update('horizonDays', event.target.value === 'all' ? 'all' : (Number(event.target.value) as HorizonDays))
            }
          >
            <option value="all">Tous les horizons</option>
            {HORIZONS.map((horizon) => (
              <option key={horizon} value={horizon}>
                {horizonLabel(horizon)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Critère
          <select value={filters.criterion} onChange={(event) => update('criterion', event.target.value as WeatherCriterion)}>
            {selectableCriteria.map((criterion) => (
              <option key={criterion} value={criterion}>
                {criterionLabels[criterion]}
              </option>
            ))}
          </select>
        </label>
      </div>
    </section>
  );
}
