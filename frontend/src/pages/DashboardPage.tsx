import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Bug,
  CheckCircle2,
  Clock3,
  Filter,
  FlaskConical,
  GitBranch,
  RefreshCw,
  Search,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  DataTable,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  Select,
  Skeleton,
  StatusBadge,
  type Column,
} from '@/components/ui';
import { ApiError, request } from '@/services/apiClient';
import {
  getHealth,
  getInvestigation,
  getMetrics,
  getRecentInvestigations,
  type RecentInvestigation,
} from '@/services/investigations';
import { buildStepTimeline, type TimelineEvent } from '@/services/reportAggregation';
import { mapStepsToStages } from '@/services/stageMapping';
import type { InvestigationStatus, MetricsResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';

const ALL_STATUSES: InvestigationStatus[] = ['PENDING', 'RUNNING', 'COMPLETED', 'BLOCKED', 'FAILED', 'NEEDS_REVIEW'];

interface ObservabilityOverview {
  mode?: string;
  prometheus?: { configured?: boolean; mode?: string };
  loki?: { configured?: boolean; mode?: string };
  notes?: string[];
}

type HealthResponse = Awaited<ReturnType<typeof getHealth>>;
type DashboardRow = RecentInvestigation & { severity?: string | null };

interface ActivityEvent extends TimelineEvent {
  investigationId: string;
  investigationTitle: string;
}

function message(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : error instanceof Error ? error.message : fallback;
}

function formatDateTime(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

function shortRepo(url: string): string {
  return url.replace(/^https?:\/\//, '').replace(/\.git$/, '');
}

function MetricSkeleton({ label }: { label: string }) {
  return (
    <Card className="relative overflow-hidden">
      <div className="h-1 w-full bg-border-subtle" aria-hidden />
      <div className="px-4 py-3.5 sm:px-5">
        <p className="bl-label">{label}</p>
        <Skeleton className="mt-3 h-8 w-16" />
        <Skeleton className="mt-2.5 h-3 w-28" />
      </div>
    </Card>
  );
}

export function DashboardPage() {
  const { activeProject } = useAuth();
  const [tick, setTick] = useState(0);
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState<RecentInvestigation[] | null>(null);
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [observability, setObservability] = useState<ObservabilityOverview | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [metricsError, setMetricsError] = useState<string | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [observabilityError, setObservabilityError] = useState<string | null>(null);
  const [activity, setActivity] = useState<ActivityEvent[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<InvestigationStatus | 'ALL'>('ALL');
  const [sortKey, setSortKey] = useState('updated_at');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');

  const refresh = useCallback(() => setTick((value) => value + 1), []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setListError(null);
    setMetricsError(null);
    setHealthError(null);
    setObservabilityError(null);

    // Every endpoint settles independently so one failure never blanks the dashboard.
    Promise.allSettled([
      getHealth(),
      getRecentInvestigations(activeProject?.id),
      getMetrics(activeProject?.id),
      request<ObservabilityOverview>('/observability/overview'),
    ]).then(([healthRes, listRes, metricsRes, obsRes]) => {
      if (!active) return;

      if (healthRes.status === 'fulfilled') {
        setHealth(healthRes.value);
      } else {
        setHealth(null);
        setHealthError(message(healthRes.reason, 'Health check failed.'));
      }

      if (listRes.status === 'fulfilled') {
        setItems(listRes.value);
      } else {
        setItems(null);
        setListError(message(listRes.reason, 'Could not load investigations.'));
      }

      if (metricsRes.status === 'fulfilled') {
        setMetrics(metricsRes.value);
      } else {
        setMetrics(null);
        setMetricsError(message(metricsRes.reason, 'Could not load metrics.'));
      }

      if (obsRes.status === 'fulfilled') {
        setObservability(obsRes.value);
      } else {
        setObservability(null);
        setObservabilityError(message(obsRes.reason, 'Observability overview unavailable.'));
      }
      setLoading(false);

      // Activity is built only from real step timestamps of recent investigations.
      if (listRes.status !== 'fulfilled' || listRes.value.length === 0) {
        setActivity([]);
        return;
      }
      const top = listRes.value.slice(0, 4);
      Promise.allSettled(top.map((item) => getInvestigation(item.id))).then((details) => {
        if (!active) return;
        const events: ActivityEvent[] = [];
        details.forEach((result, index) => {
          if (result.status !== 'fulfilled') return;
          buildStepTimeline(result.value.steps).forEach((event) => {
            events.push({
              ...event,
              investigationId: result.value.id,
              investigationTitle: top[index].title,
            });
          });
        });
        events.sort((a, b) => b.at.localeCompare(a.at));
        setActivity(events.slice(0, 8));
      });
    });

    return () => { active = false; };
  }, [activeProject?.id, tick]);

  const byStatus = metrics?.by_status ?? {};
  const totalInvestigations = metrics ? metrics.total : items ? items.length : '—';
  const open = metrics
    ? (byStatus.PENDING ?? 0) + (byStatus.RUNNING ?? 0)
    : items
      ? items.filter((item) => item.status === 'PENDING' || item.status === 'RUNNING').length
      : '—';
  const completed = metrics
    ? (byStatus.COMPLETED ?? 0)
    : items
      ? items.filter((item) => item.status === 'COMPLETED').length
      : '—';
  const verifiedFixes = metrics ? (metrics.test_outcomes.PASSED ?? 0) : '—';
  const pendingReviews = items
    ? items.filter((item) => item.status === 'NEEDS_REVIEW' || item.verification_status === 'NEEDS_REVIEW').length
    : '—';

  const rows = useMemo<DashboardRow[]>(() => items ?? [], [items]);
  const hasSeverity = useMemo(
    () => rows.some((row) => Boolean(row.severity)),
    [rows]
  );
  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    return rows.filter((item) => {
      if (statusFilter !== 'ALL' && item.status !== statusFilter) return false;
      if (!query) return true;
      return [item.title, item.id, item.repo_url, item.commit_sha]
        .some((field) => field?.toLowerCase().includes(query));
    });
  }, [rows, search, statusFilter]);

  const columns = useMemo<Column<DashboardRow>[]>(() => {
    const cols: Column<DashboardRow>[] = [
      {
        key: 'id',
        header: 'ID',
        render: (row) => <span className="font-mono text-[11px] font-bold text-ink">{row.id.slice(0, 8)}</span>,
        sortValue: (row) => row.id,
      },
      {
        key: 'title',
        header: 'Title',
        render: (row) => (
          <span className="block max-w-[22rem] truncate font-semibold text-ink" title={row.title}>
            {row.title}
          </span>
        ),
        sortValue: (row) => row.title,
      },
      {
        key: 'repository',
        header: 'Repository',
        render: (row) => row.repo_url
          ? <span className="font-mono text-[11px] text-ink-muted" title={row.repo_url}>{shortRepo(row.repo_url)}</span>
          : <span className="text-ink-muted">—</span>,
      },
    ];
    if (hasSeverity) {
      cols.push({
        key: 'severity',
        header: 'Severity',
        render: (row) => row.severity ? <StatusBadge status={row.severity} /> : <span className="text-ink-muted">—</span>,
        sortValue: (row) => row.severity ?? null,
      });
    }
    cols.push(
      {
        key: 'status',
        header: 'Status',
        render: (row) => <StatusBadge status={row.status} dot />,
        sortValue: (row) => row.status,
      },
      {
        key: 'updated_at',
        header: 'Updated',
        render: (row) => (
          <span className="flex items-center gap-1 whitespace-nowrap font-mono text-[11px] text-ink-muted">
            <Clock3 className="h-3 w-3" />{formatDateTime(row.updated_at)}
          </span>
        ),
        sortValue: (row) => Date.parse(row.updated_at) || 0,
      },
      {
        key: 'action',
        header: 'Action',
        render: (row) => (
          <Link
            to={`/investigations/${row.id}`}
            className="inline-flex items-center gap-1 font-headline text-xs font-bold text-accent-blue hover:underline"
          >
            Inspect <ArrowRight className="h-3 w-3" />
          </Link>
        ),
      }
    );
    return cols;
  }, [hasSeverity]);

  const healthTone = !health ? 'neutral' : health.status === 'ok' ? 'success' : health.status === 'degraded' ? 'warning' : 'danger';

  return (
    <div className="flex flex-1 flex-col">
      <PageHeader
        title="Evidence-driven bug investigation"
        eyebrow="Dashboard"
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={refresh} loading={loading} title="Refresh dashboard data">
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </Button>
            <Button variant="primary" size="sm" asChild>
              <Link to="/submit"><Bug className="h-3.5 w-3.5" /> Investigate a bug <ArrowRight className="h-3.5 w-3.5" /></Link>
            </Button>
          </>
        }
      />

      <div className="mx-auto w-full max-w-7xl flex-1 space-y-6 p-5 md:p-7">
        <p className="text-xs text-ink-muted">
          Local GPT-2 drafts, deterministic retrieval, indexed code relationships, and mandatory human review.
          {activeProject && <span className="ml-2 font-mono text-[11px] font-semibold text-ink">Project: {activeProject.name}</span>}
        </p>

        {metricsError && (
          <ErrorState code="METRICS_ERROR" message={metricsError} onRetry={refresh} />
        )}

        <section className="grid grid-cols-2 gap-3 lg:grid-cols-5" aria-label="Overview metrics">
          {loading ? (
            <>
              <MetricSkeleton label="Total investigations" />
              <MetricSkeleton label="Open" />
              <MetricSkeleton label="Completed" />
              <MetricSkeleton label="Verified fixes" />
              <MetricSkeleton label="Pending human reviews" />
            </>
          ) : (
            <>
              <MetricCard label="Total investigations" value={totalInvestigations} hint="Backend /metrics or /investigations" />
              <MetricCard label="Open" value={open} hint="Pending or running" tone="accent" />
              <MetricCard label="Completed" value={completed} hint="Completed investigations" tone="success" />
              <MetricCard label="Verified fixes" value={verifiedFixes} hint="PASSED test outcomes in /metrics" tone="success" />
              <MetricCard label="Pending human reviews" value={pendingReviews} hint="Needs review decisions" tone="warning" />
            </>
          )}
        </section>

        <section className="grid gap-4 xl:grid-cols-[minmax(0,1.7fr)_minmax(280px,.8fr)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle title="Recent investigations" subtitle="Live status from the backend for the active project" />
                <Link to="/investigations" className="font-headline text-xs font-bold text-accent-blue hover:underline">
                  View history →
                </Link>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <div className="relative min-w-[200px] flex-1">
                    <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
                    <input
                      type="search"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Search title, ID, repo, or commit"
                      aria-label="Search investigations"
                      className="bl-input h-9 pl-8 text-xs"
                    />
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Filter className="h-3.5 w-3.5 text-ink-muted" />
                    <Select
                      value={statusFilter}
                      onChange={(e) => setStatusFilter(e.target.value as InvestigationStatus | 'ALL')}
                      aria-label="Filter by status"
                      className="h-9 w-auto text-xs"
                    >
                      <option value="ALL">All statuses</option>
                      {ALL_STATUSES.map((value) => <option key={value} value={value}>{value}</option>)}
                    </Select>
                  </div>
                </div>

                {loading ? (
                  <LoadingState label="Loading recent investigations" rows={5} />
                ) : listError ? (
                  <ErrorState code="INVESTIGATIONS_ERROR" message={listError} onRetry={refresh} />
                ) : filtered.length ? (
                  <DataTable
                    rows={filtered}
                    columns={columns}
                    rowKey={(row) => row.id}
                    sortKey={sortKey}
                    sortDir={sortDir}
                    onSortChange={(key, dir) => { setSortKey(key); setSortDir(dir); }}
                    caption="Recent investigations"
                  />
                ) : (
                  <EmptyState
                    icon={rows.length ? 'search_off' : 'bug_report'}
                    title={rows.length ? 'No investigations match these filters' : 'No investigations in the backend'}
                    body={rows.length
                      ? 'Try another search term or status filter.'
                      : 'Submit a report to start an evidence-backed investigation.'}
                    action={rows.length ? (
                      <Button variant="secondary" size="sm" onClick={() => { setSearch(''); setStatusFilter('ALL'); }}>
                        Clear filters
                      </Button>
                    ) : (
                      <Button variant="primary" size="sm" asChild>
                        <Link to="/submit">Create your first report →</Link>
                      </Button>
                    )}
                  />
                )}
              </CardContent>
              {rows.length > 0 && (
                <CardFooter>
                  <span className="font-mono text-[11px] text-ink-muted">
                    Showing {filtered.length} of {rows.length} backend investigations
                  </span>
                  <Link to="/investigations" className="font-mono text-[11px] font-bold text-accent-blue hover:underline">
                    All investigations →
                  </Link>
                </CardFooter>
              )}
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Activity timeline" subtitle="Derived from real step timestamps recorded by the backend" />
              </CardHeader>
              <CardContent>
                {loading ? (
                  <LoadingState label="Loading recent step activity" rows={3} />
                ) : activity.length ? (
                  <ol className="space-y-2">
                    {activity.map((event, index) => (
                      <li key={`${event.investigationId}-${event.at}-${index}`} className="flex flex-wrap items-start gap-2 border-b border-border-muted pb-2 last:border-b-0 last:pb-0">
                        <span className="w-36 shrink-0 font-mono text-[11px] text-ink-muted">{formatDateTime(event.at)}</span>
                        <div className="min-w-0 flex-1">
                          <p className={event.kind === 'error' ? 'text-xs font-semibold text-accent-red' : 'text-xs font-medium text-ink'}>
                            {event.label}
                          </p>
                          <Link
                            to={`/investigations/${event.investigationId}`}
                            className="mt-0.5 block truncate font-mono text-[11px] text-accent-blue hover:underline"
                            title={event.investigationTitle}
                          >
                            {event.investigationTitle}
                          </Link>
                        </div>
                        <Badge tone={event.kind === 'error' ? 'danger' : event.kind === 'finished' ? 'success' : 'info'}>
                          {event.kind}
                        </Badge>
                      </li>
                    ))}
                  </ol>
                ) : (
                  <EmptyState
                    icon="timeline"
                    title="No step-level activity recorded yet"
                    body="This timeline shows step timestamps returned by the API. Nothing is synthesized when no steps exist."
                    className="border-0 p-4 sm:p-4"
                  />
                )}
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle title="System health" subtitle="Live /api/v1/health components" />
                {health && <Badge tone={healthTone}>{health.status}</Badge>}
              </CardHeader>
              <CardContent className="space-y-3">
                {loading ? (
                  <LoadingState label="Checking health" rows={2} />
                ) : healthError ? (
                  <ErrorState message={healthError} onRetry={refresh} />
                ) : health ? (
                  <ul className="divide-y divide-border-muted">
                    {Object.entries(health.components).map(([name, value]) => (
                      <li key={name} className="flex items-center justify-between gap-2 py-2 first:pt-0 last:pb-0">
                        <span className="bl-label">{name}</span>
                        <StatusBadge status={value} dot />
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-ink-muted">Health data unavailable.</p>
                )}

                <div className="border-t border-border-subtle pt-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="bl-label">Observability overview</p>
                    {observability?.mode && <Badge tone={observability.mode === 'live' ? 'success' : observability.mode === 'not_configured' ? 'neutral' : 'warning'}>{observability.mode}</Badge>}
                  </div>
                  {observabilityError ? (
                    <p className="mt-2 flex items-center gap-1.5 text-xs text-ink-muted">
                      <AlertTriangle className="h-3.5 w-3.5 text-accent-red" /> {observabilityError}
                    </p>
                  ) : observability ? (
                    <ul className="mt-2 space-y-1.5">
                      {observability.prometheus && (
                        <li className="flex items-center justify-between gap-2 text-xs">
                          <span className="text-ink-muted">Prometheus</span>
                          <span className="font-mono font-semibold text-ink">
                            {observability.prometheus.configured ? 'Configured' : 'Not configured'}
                            {observability.prometheus.mode ? ` · ${observability.prometheus.mode}` : ''}
                          </span>
                        </li>
                      )}
                      {observability.loki && (
                        <li className="flex items-center justify-between gap-2 text-xs">
                          <span className="text-ink-muted">Loki</span>
                          <span className="font-mono font-semibold text-ink">
                            {observability.loki.configured ? 'Configured' : 'Not configured'}
                            {observability.loki.mode ? ` · ${observability.loki.mode}` : ''}
                          </span>
                        </li>
                      )}
                      {observability.notes?.[0] && <li className="text-xs text-ink-muted">{observability.notes[0]}</li>}
                    </ul>
                  ) : (
                    <p className="mt-2 text-xs text-ink-muted">No overview data returned.</p>
                  )}
                  <Link to="/observability" className="mt-3 inline-block font-headline text-xs font-bold text-accent-blue hover:underline">
                    Check observability →
                  </Link>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Repository intelligence" subtitle="Graphify impact analysis" />
                <GitBranch className="h-4 w-4 text-ink-muted" />
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-xs leading-relaxed text-ink-muted">
                  Indexed Graphify metadata and dependency impact are available from the backend for investigations with a generated graph.
                </p>
                <Button variant="secondary" size="sm" asChild>
                  <Link to="/graph">Explore code graph →</Link>
                </Button>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Evidence first" subtitle="Deterministic classification" />
                <ShieldCheck className="h-4 w-4 text-ink-muted" />
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-xs leading-relaxed text-ink-muted">
                  GPT-2 produces labelled preliminary drafts only. Similarity, evidence, classification, risk, and verification are deterministic.
                </p>
                <Link to="/reports" className="inline-flex items-center gap-1 font-headline text-xs font-bold text-accent-blue hover:underline">
                  Explore evidence reports <ArrowRight className="h-3 w-3" />
                </Link>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Local monitoring" subtitle="Honest telemetry" />
                <Zap className="h-4 w-4 text-ink-muted" />
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-xs leading-relaxed text-ink-muted">
                  Prometheus and Loki return explicit simulated/degraded status when unconfigured. No metrics are fabricated.
                </p>
                <div className="flex items-center gap-3 text-[11px] text-ink-muted">
                  <span className="inline-flex items-center gap-1"><Activity className="h-3 w-3" /> Metrics</span>
                  <span className="inline-flex items-center gap-1"><FlaskConical className="h-3 w-3" /> Test outcomes</span>
                  <span className="inline-flex items-center gap-1"><CheckCircle2 className="h-3 w-3" /> Human review</span>
                </div>
              </CardContent>
            </Card>
          </div>
        </section>
      </div>
    </div>
  );
}
