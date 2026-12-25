import { useEffect, useState } from 'react';
import { CopyCheck, Search, AlertTriangle, CheckCircle2, XCircle, Link2 } from 'lucide-react';
import { request } from '@/services/apiClient';

type AnyObj = Record<string, any>;

export function DuplicateDetectionPage() {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [stackTrace, setStackTrace] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnyObj | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [decisions, setDecisions] = useState<AnyObj[]>([]);
  const [saving, setSaving] = useState<string | null>(null);

  const loadDecisions = async () => {
    try {
      const r = await request<AnyObj>('/duplicates/decisions');
      setDecisions(r.items || []);
    } catch {
      // endpoint may be unavailable in older backend; keep UI usable
    }
  };
  useEffect(() => { loadDecisions(); }, []);

  const runCheck = async () => {
    setLoading(true); setError(null);
    try {
      const r = await request<AnyObj>('/duplicates/check', { method: 'POST', body: JSON.stringify({ title, description, stack_trace: stackTrace, top_k: 8 }) });
      setResult(r);
    } catch (e: any) {
      setError(e?.message || 'Duplicate check failed');
    } finally { setLoading(false); }
  };

  const decide = async (candidate: AnyObj, decision: string) => {
    setSaving(candidate.record_id);
    try {
      await request('/duplicates/decisions', { method: 'POST', body: JSON.stringify({ candidate_record_id: candidate.record_id, candidate_title: candidate.title, decision, reviewer: 'ui-user', notes: 'Decision recorded from Duplicate Detection page' }) });
      await loadDecisions();
    } catch (e: any) {
      setError(e?.message || 'Failed to save decision');
    } finally { setSaving(null); }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-5 animate-fade-in">
      <div>
        <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><CopyCheck className="w-5 h-5 text-accent-green" />Duplicate Detection</h1>
        <p className="text-xs text-text-muted mt-0.5">Find similar historical issues using hybrid retrieval. Similarity is evidence, not automatic duplicate closure.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-3">
          <div className="text-sm font-semibold text-text-primary">Check a bug report</div>
          <input className="w-full h-9 rounded border border-border bg-bg-base px-3 text-sm" placeholder="Bug title" value={title} onChange={e => setTitle(e.target.value)} />
          <textarea className="w-full rounded border border-border bg-bg-base px-3 py-2 text-sm min-h-[90px]" placeholder="Description" value={description} onChange={e => setDescription(e.target.value)} />
          <textarea className="w-full rounded border border-border bg-bg-base px-3 py-2 text-sm min-h-[90px] font-mono text-xs" placeholder="Stack trace / error (optional)" value={stackTrace} onChange={e => setStackTrace(e.target.value)} />
          <button onClick={runCheck} disabled={loading} className="inline-flex items-center gap-2 text-xs px-3 py-2 rounded border border-accent-green/30 bg-accent-green/10 text-accent-green hover:bg-accent-green/15 disabled:opacity-50">
            <Search className="w-3.5 h-3.5" />{loading ? 'Checking...' : 'Check duplicates'}
          </button>
          {error && <div className="text-xs text-red-300">{error}</div>}
        </div>

        <div className="rounded-lg border border-border bg-bg-card p-4">
          <div className="text-sm font-semibold text-text-primary mb-2">Reviewer decisions (audit)</div>
          <div className="space-y-2 max-h-[320px] overflow-auto">
            {decisions.map((d) => (
              <div key={d.id} className="rounded border border-border bg-bg-elevated p-2 text-xs">
                <div className="flex justify-between gap-2"><span className="text-text-primary">{d.decision}</span><span className="text-text-muted">{d.created_at}</span></div>
                <div className="text-text-secondary mt-1">{d.candidate_title || d.candidate_record_id}</div>
                <div className="text-text-muted mt-1">Reviewer: {d.reviewer}</div>
              </div>
            ))}
            {!decisions.length && <div className="text-xs text-text-muted">No decisions recorded yet.</div>}
          </div>
        </div>
      </div>

      {result && (
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-3">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div>
              <div className="text-sm font-semibold text-text-primary">Candidates</div>
              <div className="text-xs text-text-muted">Likelihood: <span className="text-text-primary">{result.likelihood}</span> {result.top_score != null && <>• top score {result.top_score}</>}</div>
            </div>
            {result.likelihood === 'unknown' && <div className="text-[11px] text-amber-300 flex items-center gap-1"><AlertTriangle className="w-3.5 h-3.5" />Index unavailable; result is not evidence of no duplicate.</div>}
          </div>
          <div className="space-y-2">
            {(result.candidates || []).map((c: AnyObj) => (
              <div key={c.record_id} className="rounded border border-border bg-bg-elevated p-3">
                <div className="flex items-start justify-between gap-3 flex-wrap">
                  <div>
                    <div className="text-sm text-text-primary font-medium">{c.title || c.record_id}</div>
                    <div className="text-[10px] text-text-muted mt-1">score={c.score} • likelihood={c.duplicate_likelihood} • source={c.source_type}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button disabled={saving===c.record_id} onClick={() => decide(c, 'CONFIRMED_DUPLICATE')} className="text-[10px] px-2 py-1 rounded border border-accent-green/30 text-accent-green hover:bg-accent-green/10 flex items-center gap-1"><CheckCircle2 className="w-3 h-3" />Confirm</button>
                    <button disabled={saving===c.record_id} onClick={() => decide(c, 'RELATED')} className="text-[10px] px-2 py-1 rounded border border-amber-800/40 text-amber-300 hover:bg-amber-950/20 flex items-center gap-1"><Link2 className="w-3 h-3" />Related</button>
                    <button disabled={saving===c.record_id} onClick={() => decide(c, 'REJECTED')} className="text-[10px] px-2 py-1 rounded border border-red-900/40 text-red-300 hover:bg-red-950/20 flex items-center gap-1"><XCircle className="w-3 h-3" />Reject</button>
                  </div>
                </div>
                <div className="mt-2 text-xs text-text-secondary">{c.snippet || 'No snippet.'}</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {(c.reasons || []).map((r: string, i: number) => <span key={i} className="text-[10px] px-2 py-1 rounded border border-border text-text-muted">{r}</span>)}
                </div>
              </div>
            ))}
            {!result.candidates?.length && <div className="text-xs text-text-muted">No candidates returned.</div>}
          </div>
          {result.notes?.length > 0 && <div className="text-[11px] text-text-muted">{result.notes.join(' ')}</div>}
        </div>
      )}
    </div>
  );
}
