import { useEffect, useState } from 'react';
import { Bug, RefreshCw, CheckCircle2, XCircle } from 'lucide-react';
import { request } from '@/services/apiClient';

type AnyObj = Record<string, any>;

export function CrashTestingPage() {
  const [data, setData] = useState<AnyObj | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AnyObj | null>(null);

  const load = async () => {
    setLoading(true); setError(null);
    try {
      const r = await request<AnyObj>('/crash-testing/results');
      setData(r);
      if (r.results?.length) setSelected(r.results[0]);
    } catch (e: any) { setError(e?.message || 'Failed to load crash test results'); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const results = (data?.results || []) as AnyObj[];

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><Bug className="w-5 h-5 text-accent-green" />Crash Testing</h1>
          <p className="text-xs text-text-muted mt-0.5">Real CrashLab failures submitted to BugLens via HTTP. Results are loaded from generated test artifacts.</p>
        </div>
        <button onClick={load} className="flex items-center gap-2 text-xs px-3 py-2 rounded border border-border text-text-secondary hover:text-text-primary"><RefreshCw className="w-3.5 h-3.5" />Refresh</button>
      </div>

      {error && <div className="rounded border border-red-900/40 bg-red-950/20 px-3 py-2 text-xs text-red-300">{error}</div>}
      {loading && <div className="text-xs text-text-muted">Loading crash test results...</div>}

      {data && data.available === false && (
        <div className="rounded border border-amber-800/40 bg-amber-950/20 px-3 py-2 text-xs text-amber-300">{data.message} <code className="ml-2">python scripts/run_live_crashlab_validation.py</code></div>
      )}

      {data && results.length > 0 && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <Stat label="Total scenarios" value={data.total_scenarios} />
            <Stat label="Failures detected" value={data.failures_detected ?? data.reproduced_failures} />
            <Stat label="Investigations created" value={data.investigations_created} />
            <Stat label="Duplicate checks" value={data.duplicate_checks_with_response ?? data.duplicate_checks_run} />
            <Stat label="Observability" value={data.observability_mode || 'n/a'} />
          </div>
          <div className="text-[11px] text-text-muted">Mode: {data.mode || 'report'} • Source: {data._source_file} • Generated: {data.generated_at}</div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-sm font-semibold text-text-primary mb-3">Scenarios</div>
              <div className="overflow-auto max-h-[520px]">
                <table className="w-full text-xs">
                  <thead className="text-text-muted border-b border-border">
                    <tr><th className="text-left py-2 pr-2">ID</th><th className="text-left py-2 pr-2">Scenario</th><th className="text-left py-2 pr-2">HTTP</th><th className="text-left py-2 pr-2">Duplicate</th><th className="text-left py-2">Investigation</th></tr>
                  </thead>
                  <tbody>
                    {results.map((r) => (
                      <tr key={r.scenario_id} className={`border-b border-border/40 cursor-pointer hover:bg-bg-elevated/50 ${selected?.scenario_id===r.scenario_id?'bg-bg-elevated/60':''}`} onClick={() => setSelected(r)}>
                        <td className="py-2 pr-2 text-text-primary">{r.scenario_id}</td>
                        <td className="py-2 pr-2 text-text-secondary">{r.title || r.category}</td>
                        <td className="py-2 pr-2">{r.actual_status_code}</td>
                        <td className="py-2 pr-2">{r.buglens_duplicate_check?.likelihood ?? 'n/a'}</td>
                        <td className="py-2">{r.buglens_investigation?.investigation_id ? <span className="text-accent-green">created</span> : <span className="text-text-muted">no</span>}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-sm font-semibold text-text-primary mb-3">Scenario detail</div>
              {selected ? (
                <div className="space-y-3 text-xs">
                  <div><div className="text-text-muted">Scenario</div><div className="text-text-primary font-medium">{selected.scenario_id} — {selected.title}</div></div>
                  <div className="grid grid-cols-2 gap-2">
                    <Info label="Category" value={selected.category} />
                    <Info label="Endpoint" value={selected.endpoint} />
                    <Info label="Expected" value={selected.expected} />
                    <Info label="Actual HTTP" value={String(selected.actual_status_code)} />
                  </div>
                  <div>
                    <div className="text-text-muted mb-1">Actual error/response</div>
                    <pre className="bg-bg-base border border-border rounded p-2 overflow-auto max-h-40 text-[11px] text-text-secondary whitespace-pre-wrap">{JSON.stringify(selected.actual_body || selected.actual_error, null, 2)}</pre>
                  </div>
                  <div>
                    <div className="text-text-muted mb-1">BugLens duplicate check</div>
                    <pre className="bg-bg-base border border-border rounded p-2 overflow-auto max-h-32 text-[11px] text-text-secondary whitespace-pre-wrap">{JSON.stringify(selected.buglens_duplicate_check, null, 2)}</pre>
                  </div>
                  <div>
                    <div className="text-text-muted mb-1">BugLens investigation</div>
                    <pre className="bg-bg-base border border-border rounded p-2 overflow-auto max-h-32 text-[11px] text-text-secondary whitespace-pre-wrap">{JSON.stringify(selected.buglens_investigation, null, 2)}</pre>
                  </div>
                  <div className="flex items-center gap-2 text-[11px]">
                    {selected.failure_detected ? <><XCircle className="w-3.5 h-3.5 text-red-300" /><span className="text-red-300">Failure detected</span></> : <><CheckCircle2 className="w-3.5 h-3.5 text-accent-green" /><span className="text-accent-green">No failure / control case</span></>}
                  </div>
                </div>
              ) : <div className="text-xs text-text-muted">Select a scenario.</div>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-lg border border-border bg-bg-card p-3">
      <div className="text-[10px] uppercase tracking-wide text-text-muted">{label}</div>
      <div className="mt-1 text-lg font-semibold text-text-primary">{String(value ?? '—')}</div>
    </div>
  );
}
function Info({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded border border-border bg-bg-elevated p-2">
      <div className="text-[10px] text-text-muted">{label}</div>
      <div className="text-text-secondary break-words">{String(value ?? '')}</div>
    </div>
  );
}
