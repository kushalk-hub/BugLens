import { useEffect, useState } from 'react';
import { ShieldAlert, RefreshCw, AlertTriangle } from 'lucide-react';
import { request } from '@/services/apiClient';

type AnyObj = Record<string, any>;

function badge(category: string) {
  if (category === 'high') return 'text-red-300 border-red-900/40 bg-red-950/20';
  if (category === 'medium') return 'text-amber-300 border-amber-800/40 bg-amber-950/20';
  return 'text-accent-green border-accent-green/30 bg-accent-green/10';
}

export function ReleaseRiskPage() {
  const [data, setData] = useState<AnyObj | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await request<AnyObj>('/risk/project');
      setData(res);
    } catch (e: any) {
      setError(e?.message || 'Failed to load release risk');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><ShieldAlert className="w-5 h-5 text-accent-green" />Release Risk Assessment</h1>
          <p className="text-xs text-text-muted mt-0.5">Transparent rule-based risk score computed from real investigation records. Not a statistical probability.</p>
        </div>
        <button onClick={load} className="flex items-center gap-2 text-xs px-3 py-2 rounded border border-border text-text-secondary hover:text-text-primary"><RefreshCw className="w-3.5 h-3.5" />Refresh</button>
      </div>

      <div className="flex items-start gap-2 rounded-md border border-amber-800/40 bg-amber-950/20 px-3 py-2.5 text-[11px] text-amber-300">
        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <span>{data?.disclaimer || 'This score is a transparent rule-based heuristic derived from recorded investigation evidence. It is not a statistical probability of failure.'}</span>
      </div>

      {error && <div className="rounded border border-red-900/40 bg-red-950/20 px-3 py-2 text-xs text-red-300">{error}</div>}
      {loading && <div className="text-xs text-text-muted">Loading risk assessment...</div>}

      {data && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted">Project risk score</div>
              <div className="mt-1 text-2xl font-bold text-text-primary">{data.score}</div>
              <div className={`mt-2 inline-flex text-[10px] px-2 py-1 rounded border capitalize ${badge(data.category)}`}>{data.category}</div>
            </div>
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted">Investigations</div>
              <div className="mt-1 text-2xl font-bold text-text-primary">{data.investigation_count}</div>
            </div>
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted">High risk</div>
              <div className="mt-1 text-2xl font-bold text-text-primary">{data.high_risk_count}</div>
            </div>
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-[10px] uppercase tracking-wide text-text-muted">Method</div>
              <div className="mt-1 text-sm font-medium text-text-primary">{data.method}</div>
              <div className="mt-1 text-[10px] text-text-muted">Generated {data.generated_at}</div>
            </div>
          </div>

          <div className="rounded-lg border border-border bg-bg-card p-4">
            <h2 className="text-sm font-semibold text-text-primary mb-3">Investigation risk breakdown</h2>
            <div className="space-y-2">
              {(data.investigations || []).map((inv: any) => (
                <div key={inv.investigation_id} className="rounded border border-border bg-bg-elevated p-3">
                  <div className="flex items-center justify-between gap-3 flex-wrap">
                    <div>
                      <div className="text-sm text-text-primary font-medium">{inv.title || inv.investigation_id}</div>
                      <div className="text-[10px] text-text-muted">{inv.investigation_id} • status={inv.status} • verification={inv.verification_status || 'none'}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-text-primary">{inv.score}</span>
                      <span className={`text-[10px] px-2 py-1 rounded border capitalize ${badge(inv.category)}`}>{inv.category}</span>
                    </div>
                  </div>
                  <div className="mt-2 grid grid-cols-1 md:grid-cols-2 gap-2">
                    <div>
                      <div className="text-[10px] uppercase tracking-wide text-text-muted mb-1">Factors</div>
                      <ul className="text-xs text-text-secondary space-y-1">
                        {(inv.factors || []).map((f: any, i: number) => <li key={i}>[{f.weight > 0 ? `+${f.weight}` : f.weight}] {f.evidence}</li>)}
                      </ul>
                    </div>
                    <div>
                      <div className="text-[10px] uppercase tracking-wide text-text-muted mb-1">Recommendations</div>
                      <ul className="text-xs text-text-secondary space-y-1">
                        {(inv.recommendations || []).map((r: string, i: number) => <li key={i}>- {r}</li>)}
                      </ul>
                    </div>
                  </div>
                </div>
              ))}
              {!data.investigations?.length && <div className="text-xs text-text-muted">No investigations found. Submit a bug to generate risk assessments.</div>}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
