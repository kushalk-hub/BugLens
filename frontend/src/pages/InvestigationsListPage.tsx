import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, Plus, RefreshCw } from 'lucide-react';
import { PageHeader } from '@/components/light/Panels';
import {
  Button,
  Card,
  DataTable,
  EmptyState,
  ErrorState,
  Field,
  Input,
  LoadingState,
  Select,
  StatusBadge,
  type Column,
} from '@/components/ui';
import { ApiError } from '@/services/apiClient';
import { getRecentInvestigations, type RecentInvestigation } from '@/services/investigations';
import { useAuth } from '@/contexts/AuthContext';
import type { InvestigationStatus } from '@/types';
import { cn } from '@/lib/utils';

const ALL_STATUSES: InvestigationStatus[] = ['PENDING', 'RUNNING', 'COMPLETED', 'BLOCKED', 'FAILED', 'NEEDS_REVIEW'];

type SortKey = 'updated_at' | 'created_at' | 'title' | 'status';

function shortDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

function formatRepo(url: string | null): string {
  if (!url) return '—';
  return url.replace(/^https?:\/\//, '').replace(/\.git$/, '');
}

export function InvestigationsListPage() {
  const [searchParams] = useSearchParams();
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [search, setSearch] = useState(searchParams.get('search') ?? '');
  const [status, setStatus] = useState<InvestigationStatus | 'ALL'>('ALL');
  const [sortKey, setSortKey] = useState<SortKey>('updated_at');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const load = useCallback(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getRecentInvestigations(activeProject?.id)
      .then((result) => { if (active) setItems(result); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof ApiError ? err : new ApiError('INTERNAL_ERROR', 'Unable to load investigation history.', 500));
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [activeProject?.id]);

  useEffect(() => load(), [load, refreshKey]);

  useEffect(() => {
    const fromUrl = searchParams.get('search');
    if (fromUrl !== null) setSearch(fromUrl);
  }, [searchParams]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return items.filter((item) => {
      if (status !== 'ALL' && item.status !== status) return false;
      if (!term) return true;
      return [item.title, item.id, item.repo_url, item.commit_sha]
        .some((value) => value?.toLowerCase().includes(term));
    });
  }, [items, search, status]);

  const counts = useMemo(() => {
    const byStatus: Record<string, number> = {};
    for (const item of items) byStatus[item.status] = (byStatus[item.status] ?? 0) + 1;
    return byStatus;
  }, [items]);

  const columns: Column<RecentInvestigation>[] = [
    {
      key: 'title',
      header: 'Investigation',
      sortValue: (row) => row.title,
      render: (row) => (
        <div className="min-w-0 max-w-md">
          <Link
            to={`/investigations/${row.id}`}
            className="block truncate font-headline text-[13px] font-bold text-ink hover:underline"
            title={row.title}
          >
            {row.title || row.id}
          </Link>
          <span className="mt-0.5 block font-mono text-[11px] text-ink-muted" title={row.id}>
            {row.id.slice(0, 8)}
          </span>
        </div>
      ),
    },
    {
      key: 'repo',
      header: 'Repository',
      render: (row) => (
        <span className="block max-w-[180px] truncate font-mono text-[11px] text-ink-secondary" title={row.repo_url ?? undefined}>
          {formatRepo(row.repo_url)}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      sortValue: (row) => row.status,
      render: (row) => <StatusBadge status={row.status} dot />,
    },
    {
      key: 'updated_at',
      header: 'Updated',
      sortValue: (row) => new Date(row.updated_at).getTime(),
      render: (row) => <span className="whitespace-nowrap font-mono text-[11px] text-ink-muted">{shortDate(row.updated_at)}</span>,
    },
    {
      key: 'action',
      header: 'Open',
      headerClassName: 'text-right',
      className: 'text-right',
      render: (row) => (
        <Link
          to={`/investigations/${row.id}`}
          aria-label={`Open investigation ${row.title || row.id.slice(0, 8)}`}
          className="inline-flex items-center gap-1 font-headline text-xs font-bold text-ink hover:underline"
        >
          Open <ArrowRight className="h-3.5 w-3.5" aria-hidden />
        </Link>
      ),
    },
  ];

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Workspace / Investigations"
        title="Investigation History"
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => setRefreshKey((k) => k + 1)} disabled={loading}>
              <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} aria-hidden />
              Refresh
            </Button>
            <Button variant="primary" size="sm" asChild>
              <Link to="/submit"><Plus className="h-3.5 w-3.5" aria-hidden /> New investigation</Link>
            </Button>
          </>
        }
      />

      <div className="mt-6 flex flex-wrap items-center gap-2">
        <span className="bl-label mr-1">Status overview</span>
        <span className="border border-border-subtle bg-white px-2.5 py-1 font-mono text-[11px] font-bold text-ink">
          ALL {items.length}
        </span>
        {ALL_STATUSES.filter((s) => counts[s]).map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setStatus((cur) => (cur === s ? 'ALL' : s))}
            aria-pressed={status === s}
            className={cn(
              'border px-2.5 py-1 font-mono text-[11px] font-bold transition-colors',
              status === s
                ? 'border-black bg-accent-yellow text-ink shadow-brutal-sm'
                : 'border-border-subtle bg-white text-ink-secondary hover:border-ink'
            )}
          >
            {s.replace('_', ' ')} {counts[s]}
          </button>
        ))}
      </div>

      <Card className="mt-4">
        <div className="flex flex-col gap-3 border-b border-border-subtle p-4 sm:flex-row sm:items-end">
          <Field label="Search" className="flex-1" htmlFor="investigations-search">
            <Input
              id="investigations-search"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by title, ID, repository or commit SHA"
            />
          </Field>
          <Field label="Status" htmlFor="investigations-status" className="sm:w-48">
            <Select
              id="investigations-status"
              value={status}
              onChange={(e) => setStatus(e.target.value as InvestigationStatus | 'ALL')}
            >
              <option value="ALL">All statuses</option>
              {ALL_STATUSES.map((value) => (
                <option key={value} value={value}>{value.replace('_', ' ')}</option>
              ))}
            </Select>
          </Field>
          <Field label="Sort" htmlFor="investigations-sort" className="sm:w-44">
            <Select
              id="investigations-sort"
              value={`${sortKey}:${sortDir}`}
              onChange={(e) => {
                const [key, dir] = e.target.value.split(':');
                setSortKey(key as SortKey);
                setSortDir(dir as 'asc' | 'desc');
              }}
            >
              <option value="updated_at:desc">Recently updated</option>
              <option value="created_at:desc">Newest first</option>
              <option value="title:asc">Title A–Z</option>
              <option value="status:asc">Status A–Z</option>
            </Select>
          </Field>
        </div>

        {loading ? (
          <div className="p-4"><LoadingState label="Loading investigations" rows={5} /></div>
        ) : error ? (
          <div className="p-4"><ErrorState code={error.code} message={error.message} onRetry={() => setRefreshKey((k) => k + 1)} /></div>
        ) : (
          <DataTable
            rows={filtered}
            columns={columns}
            rowKey={(row) => row.id}
            sortKey={sortKey}
            sortDir={sortDir}
            onSortChange={(key, dir) => { setSortKey(key as SortKey); setSortDir(dir); }}
            caption="Investigations"
            empty={
              <div className="p-4">
                <EmptyState
                  icon={items.length ? 'search_off' : 'history'}
                  title={items.length ? 'No investigations match these filters' : 'No investigations recorded yet'}
                  body={
                    items.length
                      ? 'Try a different search term or status filter.'
                      : 'Submit a bug to start an investigation. Results returned by the API will appear here.'
                  }
                  action={!items.length && (
                    <Button variant="primary" size="sm" asChild>
                      <Link to="/submit"><Plus className="h-3.5 w-3.5" aria-hidden /> Triage a bug</Link>
                    </Button>
                  )}
                />
              </div>
            }
          />
        )}
      </Card>

      <p className="mt-3 text-xs text-ink-muted">
        {activeProject
          ? `Showing investigations for workspace "${activeProject.name}".`
          : 'Showing investigations returned by the API for the default workspace.'}
      </p>
    </div>
  );
}
