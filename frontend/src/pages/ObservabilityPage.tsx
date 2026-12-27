import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, RefreshCw, Server, FileText } from 'lucide-react';
import { request } from '@/services/apiClient';

type AnyObj = Record<string, any>;

export function ObservabilityPage() {
  const [data, setData] = useState<AnyObj | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await request<AnyObj>('/observability/overview');
      setData(res);
    } catch (e: any) {
      setError(e?.message || 'Failed to load observability data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const mode = data?.mode || 'unknown';
  const sim = mode === 'simulated' || mode === 'degraded';

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><Activity className="w-5 h-5 text-accent-green" />Observability Intelligence</h1>
          <p className="text-xs text-text-muted mt-0.5">Metrics and logs correlated for investigation context. Live when Prometheus/Loki are configured; explicitly simulated otherwise.</p>
        </div>
        <button onClick={load} className="flex items-center gap-2 text-xs px-3 py-2 rounded border border-border text-text-secondary hover:text-text-primary"><RefreshCw className="w-3.5 h-3.5" />Refresh</button>
      </div>

      {sim && (
        <div className="flex items-start gap-2 rounded-md border border-[#a36b00] bg-[#fff4d6] px-3 py-2.5 text-[11px] text-[#7a5000]">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>Simulation/degraded mode: displayed metrics/logs are labeled as simulated or fallback data. They are not live production telemetry.</span>
        </div>
      )}
      {error && <div className="rounded border border-[#b3261e] bg-[#fdeceb] px-3 py-2 text-xs text-[#8c1d18]">{error}</div>}
      {loading && <div className="text-xs text-text-muted">Loading observability data...</div>}

      {data && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted">Mode</div>
              <div className="mt-1 text-lg font-semibold text-text-primary capitalize">{mode}</div>
              <div className="mt-2 text-xs text-text-secondary">{data.notes?.[0]}</div>
            </div>
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted flex items-center gap-2"><Server className="w-3.5 h-3.5" />Prometheus</div>
              <div className="mt-1 text-sm text-text-primary">{data.prometheus?.configured ? 'Configured' : 'Not configured'}</div>
              <div className="mt-1 text-xs text-text-secondary">Mode: {data.prometheus?.mode || 'n/a'}</div>
            </div>
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted flex items-center gap-2"><FileText className="w-3.5 h-3.5" />Loki</div>
              <div className="mt-1 text-sm text-text-primary">{data.loki?.configured ? 'Configured' : 'Not configured'}</div>
              <div className="mt-1 text-xs text-text-secondary">Mode: {data.loki?.mode || 'n/a'}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-semibold text-text-primary">Metrics</h2>
                <span className="text-[10px] px-2 py-1 rounded border border-border text-text-muted">{data.metrics?.label}</span>
              </div>
              {data.metrics?.summary && (
                <div className="grid grid-cols-2 gap-2 mb-3 text-xs">
                  {Object.entries(data.metrics.summary).map(([k,v]) => (
                    <div key={k} className="rounded border border-border bg-bg-elevated px-2 py-2">
                      <div className="text-text-muted">{k}</div>
                      <div className="text-text-primary font-medium">{String(v)}</div>
                    </div>
                  ))}
                </div>
              )}
              <div className="space-y-1 max-h-72 overflow-auto">
                {(data.metrics?.result || []).slice(-20).map((sample: AnyObj, i: number) => {
                  const labels = Object.entries(sample.metric || {})
                    .filter(([name]) => name !== '__name__')
                    .map(([name, value]) => `${name}=${value}`)
                    .join(' · ');
                  return (
                    <div key={`${labels}-${i}`} className="text-[11px] text-text-secondary border-b border-border/40 py-1 flex justify-between gap-3">
                      <span>{labels || sample.metric?.__name__ || 'metric'}</span>
                      <span className="font-medium">{sample.value?.[1] ?? sample.value ?? 'n/a'}</span>
                    </div>
                  );
                })}
                {(data.metrics?.series || []).slice(-10).map((p: any, i: number) => (
                  <div key={i} className="text-[11px] text-text-secondary border-b border-border/40 py-1 flex justify-between gap-3">
                    <span>{p.timestamp}</span>
                    <span>err={p.error_rate} p95={p.latency_p95_ms}ms cpu={p.cpu_percent}%</span>
                  </div>
                ))}
                {!data.metrics?.series?.length && !data.metrics?.result?.length && <div className="text-xs text-text-muted">No metric series available.</div>}
              </div>
            </div>

            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-semibold text-text-primary">Logs</h2>
                <span className="text-[10px] px-2 py-1 rounded border border-border text-text-muted">{data.logs?.label}</span>
              </div>
              <div className="space-y-2 max-h-72 overflow-auto">
                {(data.logs?.entries || []).map((e: any, i: number) => (
                  <div key={i} className="rounded border border-border bg-bg-elevated p-2">
                    <div className="flex items-center justify-between gap-2 text-[10px] text-text-muted">
                      <span>{e.timestamp}</span>
                      <span>{e.service} / {e.level}</span>
                    </div>
                    <div className="mt-1 text-xs text-text-secondary break-words">{e.message}</div>
                  </div>
                ))}
                {!data.logs?.entries?.length && <div className="text-xs text-text-muted">No log entries available.</div>}
              </div>
              {data.logs?.patterns?.length > 0 && (
                <div className="mt-3">
                  <div className="text-[10px] uppercase tracking-wide text-text-muted mb-1">Detected patterns</div>
                  <div className="flex flex-wrap gap-2">
                    {data.logs.patterns.map((p: any, i: number) => (
                      <span key={i} className="text-[10px] px-2 py-1 rounded border border-border text-text-secondary">{p.pattern} ({p.count})</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
