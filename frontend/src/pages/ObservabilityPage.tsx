import { useCallback, useEffect, useMemo, useState } from 'react';
import { RefreshCw, Search } from 'lucide-react';
import { ApiError, request } from '@/services/apiClient';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  Field,
  Input,
  LoadingState,
  MetricCard,
  Select,
  StatusBadge,
} from '@/components/ui';
import { cn } from '@/lib/utils';

// Backend observability payloads vary by configured source (live vs simulated).
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyObj = Record<string, any>;
type RangeKey = '15m' | '1h' | 'all';

const RANGE_MS: Record<RangeKey, number> = {
  '15m': 15 * 60_000,
  '1h': 60 * 60_000,
  all: Number.POSITIVE_INFINITY,
};

function errMessage(e: unknown): string {
  return e instanceof ApiError ? `${e.code}: ${e.message}` : e instanceof Error ? e.message : String(e);
}

function parseTimestamp(value: unknown): number | null {
  if (typeof value === 'string') {
    const ms = Number.isNaN(Number(value)) ? new Date(value).getTime() : Number(value);
    return Number.isNaN(ms) ? null : ms > 1e15 ? Math.floor(ms / 1e6) : ms;
  }
  return typeof value === 'number' ? value : null;
}

export function ObservabilityPage() {
  const [overview, setOverview] = useState<AnyObj | null>(null);
  const [metrics, setMetrics] = useState<AnyObj | null>(null);
  const [logs, setLogs] = useState<AnyObj | null>(null);
  const [metricQuery, setMetricQuery] = useState('up');
  const [logQuery, setLogQuery] = useState('{job="buglens"}');
  const [range, setRange] = useState<RangeKey>('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [metricError, setMetricError] = useState<string | null>(null);
  const [logError, setLogError] = useState<string | null>(null);

  const load = useCallback(async (queryOverrides?: { metric?: string; log?: string }) => {
    const mq = queryOverrides?.metric ?? metricQuery;
    const lq = queryOverrides?.log ?? logQuery;
    setLoading(true);
    setError(null);
    setMetricError(null);
    setLogError(null);
    const [overviewRes, metricsRes, logsRes] = await Promise.allSettled([
      request<AnyObj>('/observability/overview'),
      request<AnyObj>(`/observability/metrics?query=${encodeURIComponent(mq)}`),
      request<AnyObj>(`/observability/logs?query=${encodeURIComponent(lq)}&limit=50`),
    ]);
    if (overviewRes.status === 'fulfilled') setOverview(overviewRes.value);
    else setError(errMessage(overviewRes.reason));
    if (metricsRes.status === 'fulfilled') setMetrics(metricsRes.value);
    else setMetricError(errMessage(metricsRes.reason));
    if (logsRes.status === 'fulfilled') setLogs(logsRes.value);
    else setLogError(errMessage(logsRes.reason));
    setLoading(false);
  }, [metricQuery, logQuery]);

  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const modes = [overview?.mode, metrics?.mode, logs?.mode].filter(Boolean) as string[];
  const nonLive = modes.filter((mode) => mode !== 'live');
  const modeLabel = nonLive.length ? nonLive.join(' / ') : 'live';
  const isFallback = nonLive.some((mode) => mode === 'simulated' || mode === 'degraded' || mode === 'not_configured');

  const series = useMemo(() => {
    const items: AnyObj[] = metrics?.series ?? [];
    if (range === 'all') return items;
    const cutoff = Date.now() - RANGE_MS[range];
    return items.filter((p) => {
      const ts = parseTimestamp(p.timestamp);
      return ts === null || ts >= cutoff;
    });
  }, [metrics, range]);

  const entries = useMemo(() => {
    const items: AnyObj[] = logs?.entries ?? [];
    if (range === 'all') return items;
    const cutoff = Date.now() - RANGE_MS[range];
    return items.filter((e) => {
      const ts = parseTimestamp(e.timestamp);
      return ts === null || ts >= cutoff;
    });
  }, [logs, range]);

  const promResult: AnyObj[] = metrics?.result ?? [];
  const summary: AnyObj = metrics?.summary ?? {};

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Observability"
        title="Monitoring & Logs"
        actions={
          <Button variant="secondary" size="sm" onClick={() => load()} disabled={loading}>
            <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} aria-hidden /> Refresh
          </Button>
        }
      />

      {isFallback && (
        <div role="status" className="mt-5 flex flex-wrap items-start gap-2 border-2 border-[#d9b84a] bg-accent-yellow-soft px-4 py-3 text-xs text-[#7a5000]">
          <Badge tone="warning">{modeLabel}</Badge>
          <span className="flex-1">
            {nonLive.includes('simulated') || nonLive.includes('degraded')
              ? 'Simulation or degraded fallback: displayed metrics/logs are explicitly labeled by the backend and are not live production telemetry.'
              : 'Prometheus and/or Loki are not configured. No live telemetry is available; empty panels reflect the actual backend response.'}
          </span>
        </div>
      )}

      <div className="mt-5 flex flex-wrap items-end gap-3">
        <Field label="Visible window" htmlFor="obs-range" hint="Filters returned timestamps client-side; queries always hit the backend unchanged." className="w-48">
          <Select id="obs-range" value={range} onChange={(e) => setRange(e.target.value as RangeKey)}>
            <option value="15m">Last 15 minutes</option>
            <option value="1h">Last 1 hour</option>
            <option value="all">All returned data</option>
          </Select>
        </Field>
        <span className="pb-2 font-mono text-[11px] text-ink-muted">
          Mode: <strong className="text-ink">{modeLabel}</strong>
        </span>
      </div>

      {loading && !overview && <div className="mt-5"><LoadingState label="Loading observability data" rows={4} /></div>}
      {error && <div className="mt-5"><ErrorState code="OBSERVABILITY_UNAVAILABLE" message={error} onRetry={() => load()} /></div>}

      <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Backend mode" value={<span className="text-lg capitalize">{overview?.mode ?? '—'}</span>} hint={overview?.notes?.[0]} tone={overview?.mode === 'live' ? 'success' : 'warning'} />
        <Card>
          <div className="h-1 w-full bg-ink" aria-hidden />
          <div className="px-4 py-3.5 sm:px-5">
            <p className="bl-label">Prometheus</p>
            <div className="mt-2"><StatusBadge status={overview?.prometheus?.configured ? 'CONFIGURED' : 'NOT_CONFIGURED'} label={overview?.prometheus?.configured ? 'Configured' : 'Not configured'} dot /></div>
            <p className="mt-2 font-mono text-[11px] text-ink-muted">Mode: {overview?.prometheus?.mode ?? 'n/a'}</p>
          </div>
        </Card>
        <Card>
          <div className="h-1 w-full bg-ink" aria-hidden />
          <div className="px-4 py-3.5 sm:px-5">
            <p className="bl-label">Loki</p>
            <div className="mt-2"><StatusBadge status={overview?.loki?.configured ? 'CONFIGURED' : 'NOT_CONFIGURED'} label={overview?.loki?.configured ? 'Configured' : 'Not configured'} dot /></div>
            <p className="mt-2 font-mono text-[11px] text-ink-muted">Mode: {overview?.loki?.mode ?? 'n/a'}</p>
          </div>
        </Card>
        <MetricCard label="Log entries returned" value={entries.length} hint="Within the selected visible window" />
      </div>

      {Array.isArray(overview?.notes) && overview.notes.length > 1 && (
        <Card className="mt-4">
          <CardContent className="py-3">
            <p className="bl-label mb-1.5">Backend notes</p>
            <ul className="list-disc space-y-1 pl-4 text-xs text-ink-secondary">
              {overview.notes.map((note: string, i: number) => <li key={i}>{note}</li>)}
            </ul>
          </CardContent>
        </Card>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader className="bg-bg-elevated/40">
            <CardTitle title="Metrics" subtitle={metrics?.label ?? 'No label returned'} />
            <Badge tone={metrics?.mode === 'live' ? 'success' : 'warning'}>{metrics?.mode ?? 'unknown'}</Badge>
          </CardHeader>
          <CardContent className="space-y-4">
            <form
              className="flex flex-wrap items-end gap-2"
              onSubmit={(e) => { e.preventDefault(); load({ metric: metricQuery.trim() || 'up' }); }}
            >
              <Field label="Prometheus query" htmlFor="obs-metric-query" className="min-w-[180px] flex-1">
                <Input id="obs-metric-query" value={metricQuery} onChange={(e) => setMetricQuery(e.target.value)} placeholder="up" />
              </Field>
              <Button type="submit" variant="dark" size="sm" loading={loading}>
                <Search className="h-3.5 w-3.5" aria-hidden /> Query
              </Button>
            </form>

            {metricError && <ErrorState message={metricError} onRetry={() => load({ metric: metricQuery })} />}

            {Object.keys(summary).length > 0 && (
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(summary).map(([key, value]) => (
                  <div key={key} className="border border-border-subtle bg-bg-elevated/40 px-3 py-2">
                    <p className="bl-label">{key.replace(/_/g, ' ')}</p>
                    <p className="mt-1 font-mono text-sm font-bold text-ink">{String(value)}</p>
                  </div>
                ))}
              </div>
            )}

            {series.length > 0 && (
              <div role="region" aria-label="Metric samples" tabIndex={0} className="max-h-72 overflow-auto bl-scroll">
                <table className="w-full border-collapse text-left font-mono text-[11px]">
                  <thead>
                    <tr className="border-b border-border-subtle">
                      {['Timestamp', 'Error rate', 'p95 latency', 'CPU', 'Memory'].map((h) => (
                        <th key={h} scope="col" className="py-1.5 pr-2 bl-label">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {series.map((p: AnyObj, i: number) => (
                      <tr key={i} className="border-b border-border-muted text-ink-secondary">
                        <td className="py-1.5 pr-2">{p.timestamp}</td>
                        <td className="py-1.5 pr-2 tabular-nums">{p.error_rate ?? '—'}</td>
                        <td className="py-1.5 pr-2 tabular-nums">{p.latency_p95_ms != null ? `${p.latency_p95_ms}ms` : '—'}</td>
                        <td className="py-1.5 pr-2 tabular-nums">{p.cpu_percent != null ? `${p.cpu_percent}%` : '—'}</td>
                        <td className="py-1.5 tabular-nums">{p.memory_percent != null ? `${p.memory_percent}%` : '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {promResult.length > 0 && (
              <div className="divide-y divide-border-muted font-mono text-[11px]">
                {promResult.map((sample: AnyObj, i: number) => {
                  const labels = Object.entries(sample.metric ?? {})
                    .filter(([name]) => name !== '__name__')
                    .map(([name, value]) => `${name}=${value}`)
                    .join(' · ');
                  return (
                    <div key={i} className="flex items-center justify-between gap-3 py-1.5">
                      <span className="min-w-0 truncate text-ink-secondary">{labels || sample.metric?.__name__ || 'metric'}</span>
                      <span className="shrink-0 font-bold text-ink">{sample.value?.[1] ?? sample.value ?? 'n/a'}</span>
                    </div>
                  );
                })}
              </div>
            )}

            {!series.length && !promResult.length && !Object.keys(summary).length && !metricError && (
              <EmptyState icon="analytics" title="No metric samples available" body="Metrics appear here when the configured backend source returns data." />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="bg-bg-elevated/40">
            <CardTitle title="Logs" subtitle={logs?.label ?? 'No label returned'} />
            <Badge tone={logs?.mode === 'live' ? 'success' : 'warning'}>{logs?.mode ?? 'unknown'}</Badge>
          </CardHeader>
          <CardContent className="space-y-4">
            <form
              className="flex flex-wrap items-end gap-2"
              onSubmit={(e) => { e.preventDefault(); load({ log: logQuery.trim() || '{job="buglens"}' }); }}
            >
              <Field label="Loki query" htmlFor="obs-log-query" className="min-w-[180px] flex-1">
                <Input id="obs-log-query" value={logQuery} onChange={(e) => setLogQuery(e.target.value)} />
              </Field>
              <Button type="submit" variant="dark" size="sm" loading={loading}>
                <Search className="h-3.5 w-3.5" aria-hidden /> Query
              </Button>
            </form>

            {logError && <ErrorState message={logError} onRetry={() => load({ log: logQuery })} />}

            {entries.length > 0 ? (
              <div role="region" aria-label="Log entries" tabIndex={0} className="max-h-80 overflow-auto bl-scroll">
                <ul className="space-y-2">
                  {entries.map((e: AnyObj, i: number) => (
                    <li key={i} className="border border-border-subtle bg-bg-elevated/30 p-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] text-ink-muted">
                        <span>{e.timestamp}</span>
                        <span className="flex items-center gap-1.5">
                          <span>{e.service}</span>
                          <Badge tone={String(e.level).toUpperCase() === 'ERROR' ? 'danger' : String(e.level).toUpperCase() === 'WARN' ? 'warning' : 'neutral'}>{e.level}</Badge>
                        </span>
                      </div>
                      <p className="mt-1.5 break-words font-mono text-[11px] text-ink">{e.message}</p>
                    </li>
                  ))}
                </ul>
              </div>
            ) : !logError && (
              <EmptyState icon="description" title="No log entries available" body="Log lines appear here when Loki returns entries for the query." />
            )}

            {Array.isArray(logs?.patterns) && logs.patterns.length > 0 && (
              <div>
                <p className="bl-label mb-1.5">Detected patterns</p>
                <div className="flex flex-wrap gap-1.5">
                  {logs.patterns.map((p: AnyObj, i: number) => (
                    <Badge key={i} tone={p.severity === 'error' ? 'danger' : 'warning'}>{p.pattern} ({p.count})</Badge>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
