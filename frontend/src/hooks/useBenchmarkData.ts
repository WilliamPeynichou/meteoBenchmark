import { useEffect, useState } from 'react';
import { demoBenchmarkSummary } from '../api/mockData';
import { loadBenchmark, type DataOrigin } from '../api/client';
import type { BenchmarkSummary } from '../types/weather';

export interface BenchmarkDataState {
  summary: BenchmarkSummary;
  origin: DataOrigin;
  loading: boolean;
  error?: string;
  notices: string[];
  refresh: () => void;
}

export function useBenchmarkData(): BenchmarkDataState {
  const [summary, setSummary] = useState<BenchmarkSummary>(demoBenchmarkSummary);
  const [origin, setOrigin] = useState<DataOrigin>('demo');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | undefined>();
  const [notices, setNotices] = useState<string[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(undefined);

    loadBenchmark(controller.signal)
      .then((result) => {
        setSummary(result.summary);
        setOrigin(result.origin);
        setNotices(result.notices);
      })
      .catch((exception: unknown) => {
        if (controller.signal.aborted) return;
        const message = exception instanceof Error ? exception.message : 'Chargement impossible';
        setError(message);
        setSummary(demoBenchmarkSummary);
        setOrigin('demo');
        setNotices([`Erreur de chargement (${message}) : données de démonstration utilisées.`]);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [refreshKey]);

  return {
    summary,
    origin,
    loading,
    error,
    notices,
    refresh: () => setRefreshKey((current) => current + 1),
  };
}
