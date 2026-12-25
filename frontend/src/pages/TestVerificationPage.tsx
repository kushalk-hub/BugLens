import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, FlaskConical, Play, ShieldCheck, XCircle } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { getRecentInvestigations, getReport, type RecentInvestigation } from '@/services/investigations';
import { getImpact, proposePatch, recordReview, verifyInvestigation, createDraftPR, type ImpactAnalysisResponse, type PatchProposalResponse, type VerificationResponse } from '@/services/verification';
import type { ReportResponse } from '@/types';

export function TestVerificationPage() {
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [impact, setImpact] = useState<ImpactAnalysisResponse | null>(null);
  const [proposal, setProposal] = useState<PatchProposalResponse | null>(null);
  const [verification, setVerification] = useState<VerificationResponse | null>(null);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState('');
  const [form, setForm] = useState({ previous_commit: '', fixed_commit: '', test_command: 'python -m pytest -q', approved_by: '' });

  useEffect(() => { if (!activeProject) return; getRecentInvestigations(activeProject.id).then(list => { setItems(list); if (list[0]) setSelectedId(list[0].id); }).catch(()=>{}); }, [activeProject?.id]);
  const load = async (id: string) => {
    if (!id) return; setErr(''); setMsg('');
    try { const r = await getReport(id); setReport(r); } catch { setReport(null); }
    try { setImpact(await getImpact(id)); } catch { setImpact(null); }
    setProposal(null); setVerification(null);
  };
  useEffect(() => { void load(selectedId); }, [selectedId]);

  const run = async (name: string, fn: () => Promise<void>) => { setBusy(name); setErr(''); setMsg(''); try { await fn(); } catch (e:any) { setErr(e?.message || String(e)); } finally { setBusy(''); } };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-5 animate-fade-in">
      <div>
        <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><FlaskConical className="w-5 h-5 text-accent-green" />Fix Verification</h1>
        <p className="text-xs text-text-muted mt-0.5">Evidence-driven workflow: impact analysis, patch proposal, human-approved test execution, verification result. No fake verification/PR success.</p>
      </div>
      {err && <div className="text-xs text-red-300 border border-red-900/40 bg-red-950/20 rounded px-3 py-2">{err}</div>}
      {msg && <div className="text-xs text-emerald-300 border border-emerald-900/40 bg-emerald-950/20 rounded px-3 py-2">{msg}</div>}

      <div className="grid grid-cols-1 xl:grid-cols-[320px_minmax(0,1fr)] gap-4">
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-2">
          <div className="text-sm font-semibold text-text-primary">Investigation</div>
          <select value={selectedId} onChange={e=>setSelectedId(e.target.value)} className="w-full h-9 rounded border border-border bg-bg-base px-2 text-xs text-text-secondary">
            <option value="">Select investigation</option>
            {items.map(i => <option key={i.id} value={i.id}>{i.title.slice(0,60)}</option>)}
          </select>
          <div className="text-[11px] text-text-muted">Selected: <span className="font-mono">{selectedId || 'none'}</span></div>
          <div className="pt-2 space-y-2">
            <button disabled={!selectedId || !!busy} onClick={() => run('impact', async()=>{ setImpact(await getImpact(selectedId)); setMsg('Impact analysis loaded.'); })} className="w-full text-xs px-3 py-2 rounded border border-border hover:bg-bg-hover disabled:opacity-50">Load impact analysis</button>
            <button disabled={!selectedId || !!busy} onClick={() => run('propose', async()=>{ setProposal(await proposePatch(selectedId, {})); setMsg('Patch proposal generated (candidate only).'); })} className="w-full text-xs px-3 py-2 rounded border border-accent-green/30 text-accent-green hover:bg-accent-green/10 disabled:opacity-50">Generate patch proposal</button>
            <button disabled={!selectedId || !!busy} onClick={() => run('approve', async()=>{ await recordReview(selectedId, { decision: 'APPROVE_FIX', review_note: 'Approved for verification from Fix Verification page' }); setMsg('Review decision recorded (APPROVE_FIX).'); })} className="w-full text-xs px-3 py-2 rounded border border-border hover:bg-bg-hover disabled:opacity-50">Record approval decision</button>
            <button disabled={!selectedId || !!busy} onClick={() => run('draft', async()=>{ await createDraftPR(selectedId, { title: `Fix proposal for ${selectedId.slice(0,8)}`, body: 'Generated from BugLens Fix Verification page' }); setMsg('Draft PR created.'); })} className="w-full text-xs px-3 py-2 rounded border border-border hover:bg-bg-hover disabled:opacity-50">Create draft PR (real API)</button>
          </div>
          <div className="text-[10px] text-text-muted mt-2">Draft PR uses the real backend endpoint and will return an honest error if GitHub/branch prerequisites are missing.</div>
        </div>

        <div className="space-y-4 min-w-0">
          <div className="rounded-lg border border-border bg-bg-card p-4">
            <div className="text-sm font-semibold text-text-primary mb-2">Verification run (real backend endpoint)</div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              <input className="h-9 rounded border border-border bg-bg-base px-3 text-xs" placeholder="previous_commit" value={form.previous_commit} onChange={e=>setForm({...form, previous_commit:e.target.value})} />
              <input className="h-9 rounded border border-border bg-bg-base px-3 text-xs" placeholder="fixed_commit" value={form.fixed_commit} onChange={e=>setForm({...form, fixed_commit:e.target.value})} />
              <input className="h-9 rounded border border-border bg-bg-base px-3 text-xs md:col-span-2" placeholder="test command" value={form.test_command} onChange={e=>setForm({...form, test_command:e.target.value})} />
              <input className="h-9 rounded border border-border bg-bg-base px-3 text-xs md:col-span-2" placeholder="approved_by (reviewer identity)" value={form.approved_by} onChange={e=>setForm({...form, approved_by:e.target.value})} />
            </div>
            <div className="mt-2 flex items-center gap-2">
              <button disabled={!selectedId || !!busy} onClick={() => run('verify', async()=>{ const v = await verifyInvestigation(selectedId, { previous_commit: form.previous_commit, fixed_commit: form.fixed_commit, test_command: form.test_command, approved_by: form.approved_by || 'ui-reviewer' }); setVerification(v); setMsg(`Verification completed: ${v.status}`); })} className="inline-flex items-center gap-2 text-xs px-3 py-2 rounded border border-accent-green/30 text-accent-green hover:bg-accent-green/10 disabled:opacity-50"><Play className="w-3.5 h-3.5"/>{busy==='verify'?'Running...':'Run verification'}</button>
              <span className="text-[10px] text-text-muted">Requires repo mapping + approval gate enforced by backend.</span>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Panel title="Impact analysis" icon={<ShieldCheck className="w-4 h-4 text-accent-green"/>}>
              {impact ? <pre className="text-[11px] text-text-secondary whitespace-pre-wrap overflow-auto max-h-64">{JSON.stringify(impact, null, 2)}</pre> : <Empty text="No impact analysis loaded."/>}
            </Panel>
            <Panel title="Patch proposal" icon={<AlertTriangle className="w-4 h-4 text-amber-300"/>}>
              {proposal ? <div className="space-y-2"><div className="text-xs text-text-primary">{proposal.summary}</div><div className="text-[10px] text-text-muted">Status: {proposal.status} • Confidence: {proposal.confidence}</div><pre className="text-[11px] text-text-secondary whitespace-pre-wrap overflow-auto max-h-52">{proposal.diff || 'No diff returned.'}</pre></div> : <Empty text="No patch proposal generated."/>}
            </Panel>
          </div>

          <Panel title="Verification result (actual execution evidence)" icon={verification?.status==='VERIFIED' ? <CheckCircle2 className="w-4 h-4 text-accent-green"/> : <XCircle className="w-4 h-4 text-text-muted"/>}>
            {verification ? (
              <div className="space-y-3 text-xs">
                <div className="flex flex-wrap gap-3"><Badge label="Status" value={verification.status} /><Badge label="Previous" value={verification.previous_commit} /><Badge label="Fixed" value={verification.fixed_commit} /></div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <ResultBlock title="Baseline" r={verification.baseline} />
                  <ResultBlock title="After fix" r={verification.after} />
                </div>
              </div>
            ) : <Empty text="No verification run yet. Load an investigation, record approval if required, then run verification with real commits."/>}
          </Panel>

          <Panel title="Investigation context" icon={<FlaskConical className="w-4 h-4 text-accent-green"/>}>
            {report ? <div className="text-xs text-text-secondary space-y-1"><div><span className='text-text-muted'>Title:</span> {report.bug.title}</div><div><span className='text-text-muted'>Hypotheses:</span> {report.hypotheses?.length ? report.hypotheses.map((h:any)=>h.text || h.summary || JSON.stringify(h)).join(' | ') : '—'}</div><div><span className='text-text-muted'>Unknowns:</span> {report.unknowns?.length ? report.unknowns.join(' | ') : '—'}</div><div><span className='text-text-muted'>Limitations:</span> {report.limitations?.length ? report.limitations.join(' | ') : '—'}</div></div> : <Empty text="Select an investigation."/>}
          </Panel>
        </div>
      </div>
    </div>
  );
}

function Panel({ title, icon, children }: any) { return <div className="rounded-lg border border-border bg-bg-card p-4"><div className="text-sm font-semibold text-text-primary mb-3 flex items-center gap-2">{icon}{title}</div>{children}</div>; }
function Empty({ text }: { text: string }) { return <div className="text-xs text-text-muted">{text}</div>; }
function Badge({ label, value }: any) { return <div className="rounded border border-border bg-bg-elevated px-2 py-1"><div className="text-[10px] text-text-muted">{label}</div><div className="text-text-secondary font-mono">{String(value || '—')}</div></div>; }
function ResultBlock({ title, r }: any) { return <div className="rounded border border-border bg-bg-elevated p-3"><div className="text-text-primary font-medium mb-1">{title}</div><div className="text-[11px] text-text-muted mb-2">Outcome: {r?.outcome} • Exit: {String(r?.exit_code)} • Duration: {String(r?.duration_ms)}ms</div><pre className="text-[10px] whitespace-pre-wrap overflow-auto max-h-40 text-text-secondary">{(r?.stdout || '') + (r?.stderr ? `\nSTDERR:\n${r.stderr}` : '') || 'No output captured.'}</pre></div>; }

