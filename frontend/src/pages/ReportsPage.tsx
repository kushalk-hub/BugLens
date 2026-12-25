import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, FileBarChart2, Shield } from 'lucide-react';
import { StatusPill } from '@/components/light/StatusPill';
import { getRecentInvestigations, getReport, type RecentInvestigation } from '@/services/investigations';
import type { ReportResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';

interface LoadedReport { investigation: RecentInvestigation; report: ReportResponse }

export function ReportsPage() {
  const { activeProject } = useAuth();
  const [reports, setReports] = useState<LoadedReport[]>([]);
  const [pending, setPending] = useState(0);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    if (!activeProject) return;
    getRecentInvestigations(activeProject.id).then(async (items) => {
      const results = await Promise.all(items.map(async (investigation) => {
        try { return { investigation, report: await getReport(investigation.id) }; } catch { return null; }
      }));
      setReports(results.filter((item): item is LoadedReport => item !== null));
      setPending(items.length - results.filter(Boolean).length);
    }).catch(() => setPending(0)).finally(() => setLoading(false));
  }, [activeProject?.id]);
  const verified = reports.filter(({ report }) => report.verification_status === 'VERIFIED').length;
  const review = reports.filter(({ report }) => report.review_decision === 'PENDING').length;
  return <div className="mx-auto max-w-5xl space-y-5 p-5 md:p-7">
    <div><div className="mb-2 flex items-center gap-2 font-mono text-[11px] font-bold uppercase tracking-[.18em] text-accent-green"><FileBarChart2 className="h-3.5 w-3.5"/>Evidence library</div><h1 className="text-2xl font-semibold text-text-primary">Investigation reports</h1><p className="mt-1 text-xs text-text-muted">Structured findings retrieved from the BugLens API.</p></div>
    <div className="grid grid-cols-3 gap-3"><div className="rounded-lg border border-border bg-bg-card p-4"><div className="text-2xl font-semibold text-text-primary">{loading ? '…' : reports.length}</div><div className="mt-1 text-[10px] text-text-muted">Reports available</div></div><div className="rounded-lg border border-accent-green/25 bg-accent-green/5 p-4"><div className="text-2xl font-semibold text-accent-green">{loading ? '…' : verified}</div><div className="mt-1 text-[10px] text-text-muted">Verified</div></div><div className="rounded-lg border border-amber-800/40 bg-amber-950/15 p-4"><div className="text-2xl font-semibold text-amber-400">{loading ? '…' : review}</div><div className="mt-1 text-[10px] text-text-muted">Awaiting review</div></div></div>
    <div className="flex items-start gap-2 rounded-md border border-border bg-bg-card px-4 py-3 text-[11px] leading-relaxed text-text-secondary"><Shield className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent-green"/>Reports separate user-provided facts, hypotheses, unknowns, retrieved history, code locations, and actual test outcomes. Human review remains in control.</div>
    {pending > 0 && <div className="flex items-center gap-2 rounded-md border border-amber-800/40 bg-amber-950/15 px-4 py-3 text-[11px] text-amber-300"><AlertTriangle className="h-3.5 w-3.5"/>{pending} tracked report{pending === 1 ? '' : 's'} do not have an available report yet.</div>}
    {loading ? <div className="rounded-lg border border-border bg-bg-card p-10 text-center text-xs text-text-muted">Loading reports…</div> : reports.length ? <div className="grid gap-3 md:grid-cols-2">{reports.map(({ investigation, report }) => <article key={investigation.id} className="rounded-lg border border-border bg-bg-card p-4"><h2 className="line-clamp-2 text-sm font-medium text-text-primary">{report.bug.title || investigation.title}</h2><p className="mt-1 line-clamp-2 text-[11px] text-text-muted">{report.bug.description}</p><div className="mt-3 flex flex-wrap gap-1.5"><StatusPill status={report.verification_status}/><StatusPill status={report.test_outcome}/><StatusPill status={report.review_decision}/></div><div className="mt-3 grid grid-cols-3 gap-2 text-center"><div className="rounded border border-border bg-bg-base py-2"><div className="text-sm font-semibold text-text-primary">{report.hypotheses.length}</div><div className="text-[9px] text-text-muted">Hypotheses</div></div><div className="rounded border border-border bg-bg-base py-2"><div className="text-sm font-semibold text-text-primary">{report.history_matches.length + report.code_locations.length}</div><div className="text-[9px] text-text-muted">Evidence refs</div></div><div className="rounded border border-border bg-bg-base py-2"><div className="font-mono text-xs text-text-primary">{report.policy_version}</div><div className="text-[9px] text-text-muted">Policy</div></div></div><Link to={`/investigations/${investigation.id}/report`} className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-medium text-accent-green hover:underline transition-all active:translate-x-[1px]">Open evidence report<ArrowRight className="h-3 w-3"/></Link></article>)}</div> : <div className="rounded-lg border border-border bg-bg-card px-5 py-14 text-center"><FileBarChart2 className="mx-auto h-8 w-8 text-text-muted"/><h2 className="mt-3 text-sm font-medium text-text-primary">No reports available</h2><p className="mt-1 text-xs text-text-muted">Submit an investigation to create a report, then it will appear here.</p><Link to="/submit" className="mt-4 inline-block text-xs text-accent-green hover:underline">Investigate a bug →</Link></div>}
  </div>;
}
