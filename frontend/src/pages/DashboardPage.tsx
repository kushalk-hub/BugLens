import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, ArrowRight, Bug, CheckCircle2, Clock3, FlaskConical, GitBranch, ShieldCheck, Zap } from 'lucide-react';
import { StatusBadge } from '@/components/StatusBadge';
import { ApiError } from '@/services/apiClient';
import { getHealth, getRecentInvestigations, type RecentInvestigation } from '@/services/investigations';
import { cn } from '@/lib/utils';
import { useAuth } from '@/contexts/AuthContext';

function Metric({ label, value, icon, detail, accent = false }: { label: string; value: string | number; icon: React.ReactNode; detail: string; accent?: boolean }) {
  return <div className={cn('rounded-lg border bg-bg-card p-4', accent ? 'border-accent-green/25 bg-accent-green/5' : 'border-border')}>
    <div className="flex justify-between text-text-muted"><span className="text-[10px] uppercase tracking-[.14em]">{label}</span><span className={accent ? 'text-accent-green' : ''}>{icon}</span></div>
    <div className={cn('mt-3 text-2xl font-semibold tracking-tight', accent ? 'text-accent-green' : 'text-text-primary')}>{value}</div>
    <div className="mt-1 text-[10px] text-text-muted">{detail}</div>
  </div>;
}

export function DashboardPage() {
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [health, setHealth] = useState<'checking' | 'online' | 'offline'>('checking');
  const [loadError, setLoadError] = useState('');
  useEffect(() => {
    getHealth().then((result) => setHealth(result.status === 'down' ? 'offline' : 'online')).catch(() => setHealth('offline'));
    if (activeProject) getRecentInvestigations(activeProject.id).then(setItems).catch((error: unknown) => setLoadError(error instanceof ApiError ? error.message : 'Could not load recent investigations.'));
  }, [activeProject?.id]);
  const active = items.filter((item) => ['PENDING', 'RUNNING'].includes(item.status)).length;
  const completed = items.filter((item) => item.status === 'COMPLETED').length;
  const recent = [...items].sort((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at)).slice(0, 6);
  const healthLabel = health === 'checking' ? 'Checking API' : health === 'online' ? 'API reachable' : 'API unavailable';

  return <div className="mx-auto max-w-7xl space-y-6 p-5 md:p-7">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-[.18em] text-accent-green"><span className="h-1.5 w-1.5 rounded-full bg-accent-green"/>Engineering workspace</div><h1 className="text-2xl font-semibold tracking-tight text-text-primary">Good evening. Let's find the signal.</h1><p className="mt-1 text-sm text-text-muted">Investigate defects with traceable evidence, repository context, and verification.</p></div>
      <Link to="/submit" className="inline-flex items-center gap-2 rounded-md bg-accent-green px-4 py-2.5 text-xs font-semibold text-bg-base shadow-glow-green-sm transition hover:bg-accent-green-dim"><Bug className="h-4 w-4"/>Investigate a bug<ArrowRight className="h-3.5 w-3.5"/></Link>
    </div>

    <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border bg-bg-surface px-3 py-2 text-[11px] text-text-muted">
      <span className="flex items-center gap-2"><span className={cn('h-1.5 w-1.5 rounded-full', health === 'online' ? 'bg-accent-green' : health === 'offline' ? 'bg-severity-high' : 'bg-amber-400')}/>{healthLabel}<span className="text-border-bright">/</span> Metrics reflect investigations submitted from this browser.</span>
      <span className="font-mono text-[10px]">REST · /api/v1</span>
    </div>

    <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Metric label="Tracked reports" value={items.length} icon={<Bug className="h-4 w-4"/>} detail="Submitted from this browser" />
      <Metric label="In progress" value={active} icon={<Activity className="h-4 w-4"/>} detail="Pending or running" accent />
      <Metric label="Completed" value={completed} icon={<CheckCircle2 className="h-4 w-4"/>} detail="Current local history" />
      <Metric label="Test executions" value="—" icon={<FlaskConical className="h-4 w-4"/>} detail="Not available from current API" />
    </section>

    <section className="grid gap-4 xl:grid-cols-[minmax(0,1.7fr)_minmax(280px,.8fr)]">
      <div className="overflow-hidden rounded-lg border border-border bg-bg-card">
        <div className="flex items-center justify-between border-b border-border px-4 py-3"><div><h2 className="text-sm font-medium text-text-primary">Recent investigations</h2><p className="mt-0.5 text-[10px] text-text-muted">Live status for known report IDs</p></div><Link to="/investigations" className="text-[11px] text-accent-green hover:underline">View history →</Link></div>
        {loadError ? <div className="p-5 text-xs text-severity-high">{loadError}</div> : recent.length ? <div className="divide-y divide-border">{recent.map((item) => <Link key={item.id} to={`/investigations/${item.id}`} className="flex items-center gap-3 px-4 py-3 transition hover:bg-bg-hover">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-border bg-bg-elevated text-accent-green"><Bug className="h-3.5 w-3.5"/></div>
          <div className="min-w-0 flex-1"><div className="truncate text-xs font-medium text-text-primary">{item.title}</div><div className="mt-1 flex items-center gap-2 text-[10px] text-text-muted"><span className="font-mono">{item.commit_sha ? item.commit_sha.slice(0, 7) : 'No commit'}</span><span>·</span><Clock3 className="h-3 w-3"/><span>{new Date(item.updated_at).toLocaleString()}</span></div></div>
          <StatusBadge status={item.status}/><ArrowRight className="h-3.5 w-3.5 text-text-muted"/>
        </Link>)}</div> : <div className="flex flex-col items-center px-5 py-12 text-center"><div className="mb-3 rounded-full border border-border bg-bg-elevated p-3 text-text-muted"><Bug className="h-5 w-5"/></div><h3 className="text-sm font-medium text-text-primary">No investigations tracked yet</h3><p className="mt-1 max-w-sm text-xs text-text-muted">Submit a report to start an evidence-backed investigation. New reports will appear here.</p><Link to="/submit" className="mt-4 text-xs font-medium text-accent-green hover:underline">Create your first report →</Link></div>}
      </div>
      <div className="space-y-4">
        <div className="rounded-lg border border-border bg-bg-card p-4"><div className="flex items-center gap-2"><GitBranch className="h-4 w-4 text-accent-green"/><h2 className="text-sm font-medium text-text-primary">Repository intelligence</h2></div><div className="mt-4 rounded-md border border-dashed border-border-bright/40 bg-bg-base p-4"><div className="flex items-start gap-3"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400"/><div><p className="text-xs font-medium text-text-primary">Repository indexing is not exposed yet</p><p className="mt-1 text-[11px] leading-relaxed text-text-muted">Investigations can include a repository URL, but the current API has no repository inventory or sync endpoint.</p><Link to="/repositories" className="mt-3 inline-block text-[11px] text-accent-green hover:underline">View repository setup →</Link></div></div></div></div>
        <div className="rounded-lg border border-border bg-bg-card p-4"><div className="flex items-center gap-2"><ShieldCheck className="h-4 w-4 text-accent-green"/><h2 className="text-sm font-medium text-text-primary">Evidence first</h2></div><p className="mt-2 text-xs leading-relaxed text-text-muted">BugLens keeps user reports, hypotheses, and verified evidence distinct. Test and code analysis may be unavailable until those workflow steps are connected.</p><Link to="/reports" className="mt-3 inline-flex items-center gap-1 text-[11px] text-accent-green hover:underline">Explore report format <ArrowRight className="h-3 w-3"/></Link></div>
        <div className="rounded-lg border border-accent-green/20 bg-gradient-to-br from-accent-green/10 to-transparent p-4"><div className="flex items-center gap-2 text-accent-green"><Zap className="h-4 w-4"/><span className="text-xs font-semibold">Ready to investigate</span></div><p className="mt-2 text-[11px] leading-relaxed text-text-secondary">Start with a clear reproduction and include a stack trace when available.</p><Link to="/submit" className="mt-3 inline-flex rounded border border-accent-green/30 px-2.5 py-1.5 text-[10px] font-medium text-accent-green hover:bg-accent-green/10">Open bug intake</Link></div>
      </div>
    </section>
  </div>;
}
