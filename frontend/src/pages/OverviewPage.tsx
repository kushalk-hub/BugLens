import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Bug,
  CheckCircle2,
  Clock3,
  FileBarChart2,
  FlaskConical,
  Gavel,
  RefreshCw,
  Search,
  TicketCheck,
} from 'lucide-react';
import { StatusBadge } from '@/components/StatusBadge';
import { ApiError } from '@/services/apiClient';
import {
  getHealth,
  getMetrics,
  getRecentInvestigations,
  type RecentInvestigation,
} from '@/services/investigations';
import type { MetricsResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';
import './OverviewPage.css';

const investigationStatuses = [
  { key: 'COMPLETED', label: 'Completed', tone: 'success' },
  { key: 'RUNNING', label: 'Running', tone: 'blue' },
  { key: 'NEEDS_REVIEW', label: 'Needs review', tone: 'warning' },
  { key: 'PENDING', label: 'Pending', tone: 'neutral' },
  { key: 'FAILED', label: 'Failed', tone: 'danger' },
  { key: 'BLOCKED', label: 'Blocked', tone: 'muted' },
] as const;

const testOutcomes = [
  { key: 'PASSED', label: 'Passed', tone: 'success' },
  { key: 'FAILED', label: 'Failed', tone: 'danger' },
  { key: 'NOT_RUN', label: 'Not run', tone: 'neutral' },
  { key: 'INCONCLUSIVE', label: 'Inconclusive', tone: 'warning' },
] as const;

function formatAge(value: string): string {
  const timestamp = Date.parse(value);
  if (!Number.isFinite(timestamp)) return '—';
  const minutes = Math.max(0, Math.floor((Date.now() - timestamp) / 60_000));
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return days < 7 ? `${days}d ago` : new Date(timestamp).toLocaleDateString();
}

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError) return error.message;
  return error instanceof Error ? error.message : fallback;
}

function OverviewStat({
  label,
  value,
  detail,
  icon,
  tone,
  href,
}: {
  label: string;
  value: string | number;
  detail: string;
  icon: React.ReactNode;
  tone: string;
  href: string;
}) {
  return (
    <Link to={href} className="overview-stat">
      <div className="overview-stat-copy">
        <p className="overview-eyebrow">{label}</p>
        <p className="overview-stat-value">{value}</p>
        <p className="overview-stat-detail">{detail}</p>
      </div>
      <span className={`overview-stat-icon ${tone}`}>{icon}</span>
    </Link>
  );
}

function InvestigationTableRow({ item }: { item: RecentInvestigation }) {
  return (
    <tr>
      <td>
        <Link to={`/investigations/${item.id}`} className="overview-id-link">
          {item.id.slice(0, 8)}
        </Link>
      </td>
      <td className="overview-incident-cell">
        <Link to={`/investigations/${item.id}`} className="overview-incident-title">
          {item.title}
        </Link>
        {item.repo_url && <span className="overview-metadata">{item.repo_url}</span>}
      </td>
      <td><StatusBadge status={item.status} /></td>
      <td>
        {item.verification_status
          ? <StatusBadge status={item.verification_status} />
          : <span className="overview-unreported">Not reported</span>}
      </td>
      <td>
        {item.commit_sha
          ? <code className="overview-commit">{item.commit_sha.slice(0, 7)}</code>
          : <span className="overview-unreported">—</span>}
      </td>
      <td className="overview-time">{formatAge(item.updated_at)}</td>
    </tr>
  );
}

function DistributionPanel({
  title,
  icon,
  entries,
  counts,
  total,
  loading,
  error,
  emptyMessage,
}: {
  title: string;
  icon: React.ReactNode;
  entries: ReadonlyArray<{ key: string; label: string; tone: string }>;
  counts: Record<string, number>;
  total: number;
  loading: boolean;
  error: string | null;
  emptyMessage: string;
}) {
  const getCount = (key: string) => counts[key] ?? 0;

  return (
    <section className="overview-panel overview-distribution">
      <header className="overview-panel-header">
        <div className="overview-panel-title">
          <span className="overview-panel-icon">{icon}</span>
          <h2>{title}</h2>
        </div>
        <span className="overview-panel-meta">
          {loading ? 'Loading…' : error ? 'Unavailable' : `${total} total`}
        </span>
      </header>
      {error ? (
        <p className="overview-inline-message"><AlertTriangle size={14} /> Metrics unavailable.</p>
      ) : loading ? (
        <p className="overview-inline-message">Loading aggregate metrics…</p>
      ) : total === 0 ? (
        <p className="overview-inline-message">{emptyMessage}</p>
      ) : (
        <>
          <div className="overview-distribution-bar" aria-label={`${title} proportions`}>
            {entries.map((entry) => {
              const count = getCount(entry.key);
              return count > 0 ? (
                <span
                  key={entry.key}
                  className={`overview-segment ${entry.tone}`}
                  style={{ width: `${(count / total) * 100}%` }}
                  title={`${entry.label}: ${count}`}
                />
              ) : null;
            })}
          </div>
          <div className="overview-distribution-list">
            {entries.map((entry) => (
              <div className="overview-distribution-item" key={entry.key}>
                <span className={`overview-tone-dot ${entry.tone}`} />
                <span className="overview-distribution-label">{entry.label}</span>
                <strong>{getCount(entry.key)}</strong>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

export function OverviewPage() {
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [metricsError, setMetricsError] = useState<string | null>(null);
  const [recentError, setRecentError] = useState<string | null>(null);
  const [metricsLoading, setMetricsLoading] = useState(true);
  const [recentLoading, setRecentLoading] = useState(true);
  const [apiStatus, setApiStatus] = useState<'checking' | 'available' | 'degraded' | 'unavailable'>('checking');
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setMetricsLoading(true);
    setRecentLoading(true);
    setMetricsError(null);
    setRecentError(null);

    getHealth()
      .then((health) => {
        if (!cancelled) {
          setApiStatus(
            health.status === 'down'
              ? 'unavailable'
              : health.status === 'degraded' ? 'degraded' : 'available'
          );
        }
      })
      .catch(() => {
        if (!cancelled) setApiStatus('unavailable');
      });

    if (!activeProject) return () => { cancelled = true; };
    getMetrics(activeProject.id)
      .then((result) => {
        if (!cancelled) setMetrics(result);
      })
      .catch((error: unknown) => {
        if (!cancelled) setMetricsError(errorMessage(error, 'Metrics could not be loaded.'));
      })
      .finally(() => {
        if (!cancelled) setMetricsLoading(false);
      });

    getRecentInvestigations(activeProject.id)
      .then((result) => {
        if (!cancelled) setItems(result);
      })
      .catch((error: unknown) => {
        if (!cancelled) setRecentError(errorMessage(error, 'Recent investigations could not be loaded.'));
      })
      .finally(() => {
        if (!cancelled) setRecentLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [reloadTick, activeProject?.id]);

  const recent = [...items]
    .sort((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at))
    .slice(0, 5);
  const statusCount = (status: string) => metrics?.by_status[status] ?? 0;
  const activeCount = statusCount('PENDING') + statusCount('RUNNING');
  const reviewCount = statusCount('NEEDS_REVIEW');
  const testRunCount = metrics
    ? Object.values(metrics.test_outcomes).reduce((sum, count) => sum + count, 0)
    : 0;
  const healthLabel = apiStatus === 'checking'
    ? 'Checking API'
    : apiStatus === 'available' ? 'API healthy'
      : apiStatus === 'degraded' ? 'API degraded'
        : 'API unavailable';

  return (
    <div className="overview-page">
      <div className="overview-heading">
        <div>
          <div className="overview-breadcrumb"><span>Diagnostics Hub</span><span>·</span><span>Overview</span></div>
          <h1>Overview</h1>
          <p>Your AI-powered bug intelligence workspace</p>
        </div>
        <div className="overview-heading-tools">
          <span className={`overview-live-indicator ${apiStatus}`}>
            <span />
            {healthLabel}
          </span>
          <span className="overview-source-tag">Demo Fixture: none · API metrics</span>
          <button
            type="button"
            className="overview-refresh"
            onClick={() => setReloadTick((tick) => tick + 1)}
            disabled={metricsLoading || recentLoading}
            aria-label="Refresh Overview data"
          >
            <RefreshCw size={14} />
            Refresh
          </button>
        </div>
      </div>

      {metricsError && (
        <div className="overview-data-alert" role="status">
          <AlertTriangle size={15} />
          <span>Aggregate metrics unavailable: {metricsError}</span>
          <Link to="/reports">Open reports</Link>
        </div>
      )}

      <section className="overview-stats" aria-label="Investigation summary">
        <OverviewStat
          label="Total Investigations"
          value={metricsLoading ? '…' : metrics ? metrics.total : '—'}
          detail={metrics ? 'All recorded investigations' : 'Aggregate count unavailable'}
          icon={<Bug size={20} />}
          tone="blue"
          href="/investigations"
        />
        <OverviewStat
          label="Active Pipeline"
          value={metricsLoading ? '…' : metrics ? activeCount : '—'}
          detail="Pending + running"
          icon={<Activity size={20} />}
          tone="blue"
          href="/investigations"
        />
        <OverviewStat
          label="Pending Human Review"
          value={metricsLoading ? '…' : metrics ? reviewCount : '—'}
          detail="Marked needs review"
          icon={<Gavel size={20} />}
          tone="warning"
          href="/investigations"
        />
        <OverviewStat
          label="Test Verification"
          value="—"
          detail={metrics && testRunCount > 0
            ? `${testRunCount} test outcomes recorded; no verification aggregate`
            : 'Verification aggregate unavailable'}
          icon={<CheckCircle2 size={20} />}
          tone="muted"
          href="/test-verification"
        />
      </section>

      <div className="overview-main-grid">
        <section className="overview-panel overview-investigations">
          <header className="overview-panel-header">
            <div className="overview-panel-title">
              <span className="overview-panel-icon"><Search size={17} /></span>
              <div>
                <h2>Recent Investigations</h2>
                <p className="overview-panel-subtitle">Latest saved records · browser cache</p>
              </div>
            </div>
            <Link to="/investigations" className="overview-panel-link">
              View all <ArrowRight size={14} />
            </Link>
          </header>
          {recentError ? (
            <div className="overview-empty overview-empty-error">
              <AlertTriangle size={21} />
              <strong>Recent records unavailable</strong>
              <span>{recentError}</span>
            </div>
          ) : recentLoading ? (
            <div className="overview-empty"><span className="overview-loading-dot" /> Loading saved investigation records…</div>
          ) : recent.length === 0 ? (
            <div className="overview-empty">
              <span className="overview-empty-icon"><Bug size={22} /></span>
              <strong>No saved investigations yet</strong>
              <span>Real investigation records appear here after you submit a report. This view does not use sample incidents.</span>
              <Link to="/submit" className="overview-empty-action">Start an investigation <ArrowRight size={14} /></Link>
            </div>
          ) : (
            <div className="overview-table-scroll">
              <table className="overview-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Incident title</th>
                    <th>Pipeline stage</th>
                    <th>Verification</th>
                    <th>Commit</th>
                    <th>Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {recent.map((item) => <InvestigationTableRow item={item} key={item.id} />)}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <aside className="overview-panel overview-activity">
          <header className="overview-panel-header">
            <div className="overview-panel-title">
              <span className="overview-panel-icon"><Activity size={17} /></span>
              <div>
                <h2>Activity Feed</h2>
                <p className="overview-panel-subtitle">Current state from saved records</p>
              </div>
            </div>
            <span className="overview-feed-state">Record-based</span>
          </header>
          {recentLoading ? (
            <div className="overview-activity-empty">Loading recent record updates…</div>
          ) : recentError ? (
            <div className="overview-activity-empty">Recent activity unavailable: {recentError}</div>
          ) : recent.length === 0 ? (
            <div className="overview-activity-empty">
              <Clock3 size={22} />
              <strong>No recent activity</strong>
              <span>The API does not expose an event stream. Saved investigation updates will appear here.</span>
            </div>
          ) : (
            <div className="overview-activity-list">
              {recent.slice(0, 4).map((item) => (
                <Link to={`/investigations/${item.id}`} className="overview-activity-item" key={item.id}>
                  <span className="overview-activity-icon"><Activity size={15} /></span>
                  <span className="overview-activity-copy">
                    <strong>Status: {item.status.replace(/_/g, ' ').toLowerCase()}</strong>
                    <span><code>{item.id.slice(0, 8)}</code> · {item.title}</span>
                  </span>
                  <time>{formatAge(item.updated_at)}</time>
                </Link>
              ))}
            </div>
          )}
          <div className="overview-activity-footnote">No live event stream is connected.</div>
        </aside>
      </div>

      <div className="overview-distribution-grid">
        <DistributionPanel
          title="Investigation Status Distribution"
          icon={<Activity size={17} />}
          entries={investigationStatuses}
          counts={metrics?.by_status ?? {}}
          total={metrics?.total ?? 0}
          loading={metricsLoading}
          error={metricsError}
          emptyMessage="No investigation statuses recorded yet."
        />
        <DistributionPanel
          title="Test Outcome Distribution"
          icon={<FlaskConical size={17} />}
          entries={testOutcomes}
          counts={metrics?.test_outcomes ?? {}}
          total={testRunCount}
          loading={metricsLoading}
          error={metricsError}
          emptyMessage="No test outcomes recorded. Verification is not inferred from investigation completion."
        />
      </div>

      <section className="overview-quick-ops">
        <div className="overview-quick-title">
          <span className="overview-panel-icon"><Activity size={17} /></span>
          <h2>Quick Operations</h2>
        </div>
        <div className="overview-quick-links">
          <Link to="/tickets"><TicketCheck size={15} /> Tickets <ArrowRight size={13} /></Link>
          <Link to="/submit" className="primary"><Bug size={15} /> Start Investigation <ArrowRight size={13} /></Link>
          <Link to="/reports"><FileBarChart2 size={15} /> Reports <ArrowRight size={13} /></Link>
          <Link to="/graph"><FlaskConical size={15} /> Code Graph <ArrowRight size={13} /></Link>
        </div>
      </section>
    </div>
  );
}
