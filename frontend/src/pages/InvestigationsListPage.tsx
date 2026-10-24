import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { AlertCircle, ArrowRight, Bug, Clock, Filter, Plus, Search } from 'lucide-react';
import { StatusBadge } from '@/components/StatusBadge';
import { ApiError } from '@/services/apiClient';
import { getRecentInvestigations, type RecentInvestigation } from '@/services/investigations';
import { cn } from '@/lib/utils';
import type { InvestigationStatus } from '@/types';
import { useAuth } from '@/contexts/AuthContext';

const ALL_STATUSES: InvestigationStatus[] = ['PENDING', 'RUNNING', 'COMPLETED', 'BLOCKED', 'FAILED', 'NEEDS_REVIEW'];

export function InvestigationsListPage() {
  const { activeProject } = useAuth();
  const [searchParams] = useSearchParams();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [search, setSearch] = useState(searchParams.get('search') ?? '');
  const [status, setStatus] = useState<InvestigationStatus | 'ALL'>('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => { if (!activeProject) return; setLoading(true); getRecentInvestigations(activeProject.id).then(setItems).catch((err: unknown) => setError(err instanceof ApiError ? err.message : 'Unable to load investigation history.')).finally(() => setLoading(false)); }, [activeProject?.id]);
  const filtered = useMemo(() => items.filter((item) => (status === 'ALL' || item.status === status) && item.title.toLowerCase().includes(search.toLowerCase())), [items, search, status]);
  return <div className="mx-auto max-w-5xl space-y-5 p-5 md:p-7">
    <div className="flex flex-wrap items-center justify-between gap-4"><div><div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-[.18em] text-accent-green"><Bug className="h-3.5 w-3.5"/>Investigation queue</div><h1 className="text-2xl font-semibold text-text-primary">Investigations</h1><p className="mt-1 text-xs text-text-muted">Project investigations available to your account.</p></div><Link to="/submit" className="inline-flex items-center gap-2 rounded-md bg-accent-green px-3.5 py-2 text-xs font-semibold text-bg-base"><Plus className="h-4 w-4"/>New investigation</Link></div>
    <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-bg-card p-3"><div className="relative min-w-[220px] flex-1"><Search className="absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted"/><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search report titles" className="h-9 w-full rounded-md border border-border bg-bg-base pl-9 pr-3 text-xs text-text-primary outline-none focus:border-accent-green/50"/></div><div className="flex items-center gap-1.5"><Filter className="h-3.5 w-3.5 text-text-muted"/><select value={status} onChange={(e) => setStatus(e.target.value as InvestigationStatus | 'ALL')} className="h-9 rounded-md border border-border bg-bg-base px-2 text-xs text-text-secondary outline-none focus:border-accent-green/50"><option value="ALL">All statuses</option>{ALL_STATUSES.map((value) => <option key={value} value={value}>{value.replace('_', ' ')}</option>)}</select></div></div>
    {loading ? <div className="rounded-lg border border-border bg-bg-card p-10 text-center text-xs text-text-muted">Loading investigations…</div> : error ? <div className="flex items-center gap-2 rounded-md border border-red-900/40 bg-red-950/20 p-4 text-xs text-red-300"><AlertCircle className="h-4 w-4"/>{error}</div> : !filtered.length ? <div className="rounded-lg border border-border bg-bg-card px-5 py-14 text-center"><Bug className="mx-auto h-8 w-8 text-text-muted"/><h2 className="mt-3 text-sm font-medium text-text-primary">{items.length ? 'No reports match these filters' : 'No investigations yet'}</h2><p className="mx-auto mt-1 max-w-md text-xs text-text-muted">{items.length ? 'Try another search or status.' : 'Submit a report to start an investigation in this project.'}</p>{!items.length && <Link to="/submit" className="mt-4 inline-block text-xs text-accent-green hover:underline">Submit a bug →</Link>}</div> : <div className="space-y-2">{filtered.map((item) => <Link key={item.id} to={`/investigations/${item.id}`} className="group flex items-center gap-3 rounded-lg border border-border bg-bg-card p-4 transition hover:border-accent-green/25 hover:bg-bg-hover"><div className="flex h-9 w-9 items-center justify-center rounded-md border border-border bg-bg-elevated text-accent-green"><Bug className="h-4 w-4"/></div><div className="min-w-0 flex-1"><h2 className="truncate text-xs font-medium text-text-primary group-hover:text-accent-green">{item.title}</h2><div className="mt-1 flex flex-wrap items-center gap-2 text-[10px] text-text-muted"><span className="font-mono">{item.id.slice(0, 8)}</span>{item.repo_url && <><span>·</span><span className="max-w-52 truncate">{item.repo_url.replace(/^https?:\/\//, '')}</span></>}<span>·</span><Clock className="h-3 w-3"/><span>{new Date(item.created_at).toLocaleString()}</span></div></div><StatusBadge status={item.status}/><ArrowRight className={cn('h-4 w-4 text-text-muted transition group-hover:translate-x-0.5 group-hover:text-accent-green')}/></Link>)}</div>}
  </div>;
}
