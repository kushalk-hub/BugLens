import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, Bug, Clock, Filter, Plus, Search } from 'lucide-react';
import { StatusPill } from '@/components/light/StatusPill';
import { ErrorPanel, LoadingPanel } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { ApiError } from '@/services/apiClient';
import { getRecentInvestigations, type RecentInvestigation } from '@/services/investigations';
import type { InvestigationStatus } from '@/types';

const ALL_STATUSES: InvestigationStatus[] = ['PENDING', 'RUNNING', 'COMPLETED', 'BLOCKED', 'FAILED', 'NEEDS_REVIEW'];

export function InvestigationsListPage() {
  const [searchParams] = useSearchParams();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [search, setSearch] = useState(searchParams.get('search') ?? '');
  const [status, setStatus] = useState<InvestigationStatus | 'ALL'>('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => { getRecentInvestigations().then(setItems).catch((err: unknown) => setError(err instanceof ApiError ? err : new ApiError('INTERNAL_ERROR', 'Unable to load investigation history.', 500))).finally(() => setLoading(false)); }, []);
  const filtered = useMemo(() => items.filter((item) => (status === 'ALL' || item.status === status) && item.title.toLowerCase().includes(search.toLowerCase())), [items, search, status]);
  return <div className="mx-auto w-full max-w-5xl flex-1 p-5 md:p-7">
    <div className="flex flex-wrap items-center justify-between gap-4"><div><div className="mb-2 flex items-center gap-2 font-mono text-[11px] font-bold uppercase tracking-[.18em] text-[#0055ff]"><Bug className="h-3.5 w-3.5"/>Investigation queue</div><h1 className="font-headline text-2xl font-extrabold tracking-tight text-black">Investigations</h1><p className="mt-1 font-body text-xs text-[#555]">Your browser's submitted reports, with status refreshed from the API.</p></div><Link to="/submit"><LButton variant="yellow"><Plus className="h-4 w-4"/>New investigation</LButton></Link></div>
    <div className="mt-4 flex flex-wrap items-center gap-3 border-2 border-black bg-white p-3 shadow-brutal-sm"><div className="relative min-w-[220px] flex-1"><Search className="absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#555]"/><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search report titles" aria-label="Search report titles" className="h-9 w-full border-2 border-black bg-[#f5f0e8] pl-9 pr-3 font-mono text-xs text-black placeholder:text-[#777] focus:bg-white focus:outline-none"/></div><div className="flex items-center gap-1.5"><Filter className="h-3.5 w-3.5 text-[#555]"/><select value={status} onChange={(e) => setStatus(e.target.value as InvestigationStatus | 'ALL')} aria-label="Filter by status" className="h-9 border-2 border-black bg-[#f5f0e8] px-2 font-mono text-xs text-black focus:bg-white focus:outline-none"><option value="ALL">All statuses</option>{ALL_STATUSES.map((value) => <option key={value} value={value}>{value.replace('_', ' ')}</option>)}</select><span className="rounded-full border-2 border-black bg-[#f5f0e8] px-2.5 py-1 font-mono text-[11px] text-black">{filtered.length} tracked</span></div></div>
    {loading ? <div className="mt-4"><LoadingPanel message="Loading tracked investigations…"/></div> : error ? <div className="mt-4"><ErrorPanel code={error.code} message={error.message} onRetry={() => window.location.reload()} /></div> : !filtered.length ? <div className="mt-4 border-2 border-dashed border-black bg-white p-14 text-center shadow-brutal"><Bug className="mx-auto h-8 w-8 text-[#555]"/><h2 className="mt-3 font-headline text-lg font-bold text-black">{items.length ? 'No reports match these filters' : 'No tracked reports yet'}</h2><p className="mx-auto mt-1 max-w-md font-body text-xs text-[#555]">{items.length ? 'Try another search or status.' : 'The API currently has no list endpoint. Reports submitted in this browser are tracked here.'}</p>{!items.length && <Link to="/submit" className="mt-4 inline-block font-mono text-xs font-bold text-[#0055ff] underline">Submit a bug →</Link>}</div> : <div className="mt-4 space-y-2">{filtered.map((item) => <Link key={item.id} to={`/investigations/${item.id}`} className="group flex items-center gap-3 border-2 border-black bg-white p-4 shadow-brutal-sm transition-all hover:shadow-brutal active:translate-x-[2px]">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center border-2 border-black bg-[#f5f0e8] text-[#0055ff]"><Bug className="h-4 w-4"/></div>
      <div className="min-w-0 flex-1"><h2 className="truncate font-headline text-sm font-bold text-black group-hover:underline">{item.title}</h2><div className="mt-1 flex flex-wrap items-center gap-2 font-mono text-[10px] text-[#555]"><span>{item.id.slice(0, 8)}</span>{item.repo_url && <><span>·</span><span className="max-w-52 truncate">{item.repo_url.replace(/^https?:\/\//, '')}</span></>}<span>·</span><Clock className="h-3 w-3"/><span>{new Date(item.created_at).toLocaleString()}</span></div></div>
      <StatusPill status={item.status}/><ArrowRight className="h-4 w-4 text-[#555] transition group-hover:translate-x-0.5"/>
    </Link>)}</div>}
  </div>;
}
