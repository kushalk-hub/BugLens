import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw } from 'lucide-react';
import { PageHeader } from '@/components/light/Panels';
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  StatusBadge,
} from '@/components/ui';
import { getMetrics } from '@/services/investigations';
import type { MetricsResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';
import { cn } from '@/lib/utils';

/** Wall-clock average — formatted honestly (s below a minute, m/s above). */
function formatDuration(ms: number | null): string {
  if (ms === null) return '—';
  if (ms < 60_000) return `${Math.round(ms / 1000)}s`;
  const minutes = Math.floor(ms / 60_000);
  const seconds = Math.round((ms % 60_000) / 1000);
  return `${minutes}m ${seconds}s`;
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
    getMetrics(activeProject?.id)
      .then((data) => { if (!cancelled) setMetrics(data); })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Metrics could not be loaded.');
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [reloadTick, activeProject?.id]);

  const reload = useCallback(() => setReloadTick((tick) => tick + 1), []);

  const totalTests = metrics
    ? Object.values(metrics.test_outcomes).reduce((sum, count) => sum + count, 0)
    : 0;

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        title="Metrics & Telemetry"
        eyebrow="Observability / Metrics"
        actions={
          <Button variant="secondary" size="sm" onClick={reload} disabled={loading}>
            <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} aria-hidden /> Refresh
          </Button>
        }
      />

      {loading && <div className="mt-6"><LoadingState label="Loading metrics" rows={4} /></div>}

      {!loading && error && (
        <div className="mt-6"><ErrorState code="METRICS_UNAVAILABLE" message={error} onRetry={reload} /></div>
      )}

      {!loading && !error && metrics && metrics.total === 0 && (
        <div className="mt-6">
          <EmptyState
            icon="analytics"
            title="No investigations yet"
            body="Counts appear here once real investigations run. Nothing is pre-seeded or extrapolated in this view."
            action={
              <Button variant="primary" size="sm" asChild>
                <Link to="/investigations">Run an investigation</Link>
              </Button>
            }
          />
        </div>
      )}

      {!loading && !error && metrics && metrics.total > 0 && (
        <div className="mt-6 flex flex-col gap-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <MetricCard label="Total investigations" value={metrics.total} hint="Backend /metrics" />
            <MetricCard label="Avg run duration" value={formatDuration(metrics.avg_duration_ms)} hint="Wall-clock, terminal runs only" tone="accent" />
            <MetricCard label="Test runs recorded" value={totalTests} hint="All recorded test outcomes" tone="success" />
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card>
              <CardHeader className="bg-bg-elevated/40"><CardTitle title="Investigations by status" /></CardHeader>
              <CardContent>
                {Object.entries(metrics.by_status).length === 0 ? (
                  <p className="text-xs text-ink-muted">No statuses observed yet.</p>
                ) : (
                  <ul className="divide-y divide-border-muted">
                    {Object.entries(metrics.by_status).map(([status, count]) => (
                      <li key={status} className="flex items-center justify-between py-2.5">
                        <StatusBadge status={status} />
                        <span className="font-mono text-sm font-bold tabular-nums text-ink">{count}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="bg-bg-elevated/40"><CardTitle title="Test outcomes (all runs)" /></CardHeader>
              <CardContent>
                {Object.entries(metrics.test_outcomes).length === 0 ? (
                  <p className="text-xs text-ink-muted">No test runs recorded yet — outcomes appear once investigations execute tests.</p>
                ) : (
                  <ul className="divide-y divide-border-muted">
                    {Object.entries(metrics.test_outcomes).map(([outcome, count]) => (
                      <li key={outcome} className="flex items-center justify-between py-2.5">
                        <StatusBadge status={outcome} />
                        <span className="font-mono text-sm font-bold tabular-nums text-ink">{count}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>

          <p className="font-mono text-[11px] text-ink-muted">Generated at {metrics.generated_at}</p>
        </div>
      )}
    </div>
  );
}
