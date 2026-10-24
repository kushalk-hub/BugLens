import { useCallback, useEffect, useState } from 'react';
import { Check, ClipboardCheck, ExternalLink, RefreshCw, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { getReviewQueue, submitReviewDecision } from '@/services/auth';
import type { ReviewQueueItem } from '@/services/auth';

export function ReviewQueuePage() {
  const { activeProject } = useAuth();
  const canReview = Boolean(activeProject && ['ADMIN', 'PROJECT_MANAGER', 'DEVELOPER', 'QA_ENGINEER'].includes(activeProject.role));
  const [items, setItems] = useState<ReviewQueueItem[]>([]);
  const [notesById, setNotesById] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState('');
  const [message, setMessage] = useState('');

  const load = useCallback(async () => {
    if (!activeProject) { setItems([]); setLoading(false); return; }
    setLoading(true);
    try { setItems(await getReviewQueue(activeProject.id)); }
    catch (error) { setMessage(error instanceof Error ? error.message : 'Could not load the review queue.'); }
    finally { setLoading(false); }
  }, [activeProject]);

  useEffect(() => { void load(); }, [load]);

  async function decide(id: string, decision: 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED') {
    setBusyId(id); setMessage('');
    try {
      await submitReviewDecision(id, decision, notesById[id] ?? '');
      setItems((current) => current.filter((item) => item.investigation_id !== id));
      setMessage('Review decision recorded.');
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not save this review decision.'); }
    finally { setBusyId(''); }
  }

  return <div className="mx-auto max-w-5xl space-y-5 p-5 md:p-7">
    <header className="flex items-start justify-between gap-3">
      <div><div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-[.18em] text-accent-green"><ClipboardCheck className="h-3.5 w-3.5"/>Human in the loop</div><h1 className="text-2xl font-semibold text-text-primary">Review queue</h1><p className="mt-1 text-xs text-text-muted">Inspect the report and verified patch before authorizing draft PR creation.</p></div>
      <button onClick={() => void load()} className="inline-flex items-center gap-1.5 rounded border border-border px-3 py-2 text-xs text-text-secondary hover:bg-bg-elevated"><RefreshCw className="h-3.5 w-3.5"/>Refresh</button>
    </header>
    <div className="rounded-md border border-amber-800/40 bg-amber-950/15 px-4 py-3 text-[11px] leading-relaxed text-amber-200">Review records your decision and notes. Approval does not apply a patch or write to an external ticket.</div>
    {message && <p role="status" className="rounded border border-border bg-bg-card px-3 py-2 text-xs text-text-secondary">{message}</p>}
    {loading ? <div className="rounded-lg border border-border bg-bg-card p-10 text-center text-xs text-text-muted">Loading review queue…</div> : items.length ? <div className="space-y-3">{items.map((item) => <article key={item.investigation_id} className="rounded-lg border border-border bg-bg-card p-4">
      <div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-sm font-semibold text-text-primary">{item.title}</h2><p className="mt-1 text-[10px] text-text-muted">{activeProject?.name} · Completed {new Date(item.updated_at).toLocaleString()}</p></div><Link to={`/investigations/${item.investigation_id}/report`} className="inline-flex items-center gap-1 text-[11px] text-accent-green hover:underline">Inspect evidence <ExternalLink className="h-3 w-3"/></Link></div>
      <label className="mt-4 block text-[10px] font-medium uppercase tracking-wide text-text-muted">Reviewer notes <span className="normal-case tracking-normal">(optional)</span><textarea value={notesById[item.investigation_id] ?? ''} onChange={(event) => setNotesById((current) => ({ ...current, [item.investigation_id]: event.target.value }))} maxLength={2000} rows={2} placeholder="What did you confirm or what needs correction?" className="mt-1.5 w-full resize-y rounded border border-border bg-bg-base px-3 py-2 text-xs text-text-primary outline-none focus:border-accent-green" /></label>
      {canReview ? <div className="mt-3 flex flex-wrap gap-2"><button disabled={busyId === item.investigation_id} onClick={() => void decide(item.investigation_id, 'APPROVED')} className="inline-flex items-center gap-1.5 rounded bg-accent-green px-3 py-2 text-[11px] font-semibold text-black disabled:opacity-50"><Check className="h-3.5 w-3.5"/>Approve for draft PR</button><button disabled={busyId === item.investigation_id} onClick={() => void decide(item.investigation_id, 'CHANGES_REQUESTED')} className="rounded border border-amber-700/60 px-3 py-2 text-[11px] text-amber-300 disabled:opacity-50">Needs changes</button><button disabled={busyId === item.investigation_id} onClick={() => void decide(item.investigation_id, 'REJECTED')} className="inline-flex items-center gap-1.5 rounded border border-red-900/60 px-3 py-2 text-[11px] text-red-300 disabled:opacity-50"><X className="h-3.5 w-3.5"/>Dismiss</button></div> : <p className="mt-3 text-[11px] text-text-muted">You can inspect this item, but your project role is read-only.</p>}
    </article>)}</div> : <div className="rounded-lg border border-border bg-bg-card px-5 py-14 text-center"><ClipboardCheck className="mx-auto h-8 w-8 text-text-muted"/><h2 className="mt-3 text-sm font-medium text-text-primary">Nothing needs review</h2><p className="mt-1 text-xs text-text-muted">Completed investigations for this project will appear here until reviewed.</p></div>}
  </div>;
}
