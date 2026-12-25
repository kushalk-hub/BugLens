import { useEffect, useState } from 'react';
import { PageHeader, EmptyState, ErrorPanel, LoadingPanel } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { StatusPill } from '@/components/light/StatusPill';
import { getMetrics } from '@/services/investigations';
import type { MetricsResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';

/** Wall-clock average — formatted honestly (s below a minute, m/s above). */
function formatDuration(ms: number | null): string {
  if (ms === null) return '—';
  if (ms < 60_000) return `${Math.round(ms / 1000)}s`;
  const minutes = Math.floor(ms / 60_000);
  const seconds = Math.round((ms % 60_000) / 1000);
  return `${minutes}m ${seconds}s`;
}

function countEntries(counts: Record<string, number>): Array<[string, number]> {
  return Object.entries(counts);
}

export function MetricsPage() {
  const { activeProject } = useAuth();
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    if (!activeProject) return;
    getMetrics(activeProject.id)
      .then((data) => {
        if (!cancelled) setMetrics(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Metrics could not be loaded.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reloadTick, activeProject?.id]);

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-8">
      <PageHeader
        title="Metrics & Telemetry"
        eyebrow="BugLens / Metrics"
        actions={
          <LButton
            variant="white"
            onClick={() => setReloadTick((tick) => tick + 1)}
            disabled={loading}
            title="Re-fetch the aggregated counts"
          >
            <MaterialIcon name="autorenew" className="text-sm" /> Refresh
          </LButton>
        }
      />

      {loading && <LoadingPanel message="Loading metrics…" />}

      {!loading && error && (
        <div className="mt-6">
          <ErrorPanel code="METRICS_UNAVAILABLE" message={error} onRetry={() => setReloadTick((tick) => tick + 1)} />
        </div>
      )}

      {!loading && !error && metrics && metrics.total === 0 && (
        <div className="mt-6">
          <EmptyState
            icon="analytics"
            title="No investigations yet"
            body="Counts appear here once real investigations run. Nothing is pre-seeded or extrapolated in this view."
            action={
              <a href="/investigations">
                <LButton variant="yellow">Run an investigation</LButton>
              </a>
            }
          />
        </div>
      )}

      {!loading && !error && metrics && metrics.total > 0 && (
        <div className="mt-6 flex flex-col gap-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="border-2 border-black bg-white p-5 shadow-brutal-sm">
              <p className="font-mono text-xs uppercase tracking-wide text-[#4a4a4a]">Total investigations</p>
              <p className="mt-2 font-headline text-4xl font-bold">{metrics.total}</p>
            </div>
            <div className="border-2 border-black bg-white p-5 shadow-brutal-sm">
              <p className="font-mono text-xs uppercase tracking-wide text-[#4a4a4a]">Avg run duration</p>
              <p className="mt-2 font-headline text-4xl font-bold">{formatDuration(metrics.avg_duration_ms)}</p>
              <p className="mt-1 font-mono text-[11px] text-[#4a4a4a]">wall-clock, terminal runs only</p>
            </div>
            <div className="border-2 border-black bg-white p-5 shadow-brutal-sm">
              <p className="font-mono text-xs uppercase tracking-wide text-[#4a4a4a]">Test runs recorded</p>
              <p className="mt-2 font-headline text-4xl font-bold">
                {Object.values(metrics.test_outcomes).reduce((sum, count) => sum + count, 0)}
              </p>
            </div>
          </div>

          <section className="border-2 border-black bg-white p-5 shadow-brutal-sm">
            <h2 className="font-headline text-lg font-bold">Investigations by status</h2>
            {countEntries(metrics.by_status).length === 0 ? (
              <p className="mt-3 font-body text-sm text-[#4a4a4a]">No statuses observed yet.</p>
            ) : (
              <ul className="mt-4 flex flex-col gap-2">
                {countEntries(metrics.by_status).map(([status, count]) => (
                  <li key={status} className="flex items-center justify-between border border-black/10 bg-[#faf7f2] px-3 py-2">
                    <StatusPill status={status} />
                    <span className="font-mono text-sm font-bold">{count}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="border-2 border-black bg-white p-5 shadow-brutal-sm">
            <h2 className="font-headline text-lg font-bold">Test outcomes (all runs)</h2>
            {countEntries(metrics.test_outcomes).length === 0 ? (
              <p className="mt-3 font-body text-sm text-[#4a4a4a]">
                No test runs recorded yet — outcomes appear once investigations execute tests.
              </p>
            ) : (
              <ul className="mt-4 flex flex-col gap-2">
                {countEntries(metrics.test_outcomes).map(([outcome, count]) => (
                  <li key={outcome} className="flex items-center justify-between border border-black/10 bg-[#faf7f2] px-3 py-2">
                    <StatusPill status={outcome} />
                    <span className="font-mono text-sm font-bold">{count}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
