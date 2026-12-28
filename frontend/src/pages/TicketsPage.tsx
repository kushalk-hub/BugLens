import { useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  RotateCw,
  Download,
  Plus,
  Inbox,
  AlertTriangle,
  Link2,
  Timer,
  Workflow,
  TicketCheck,
  ExternalLink,
} from 'lucide-react';

/**
 * Tickets — defect repository / intake queue.
 *
 * Layout follows the Intelligence Console design (frontend/design/ …
 * buglens_tickets_management). There is no ticket backend in this build, so the
 * queue renders its real (empty) state instead of demo rows: KPI counters are
 * real zeros, filters are functional over the (empty) queue, and the void state
 * points to the actions that do exist. No synthetic ticket data is shown.
 */

type Severity = 'critical' | 'high' | 'medium' | 'low';

interface TicketRow {
  id: string;
  title: string;
  symptoms: string;
  source: string;
  severity: Severity;
  created_at: string;
  linked_investigation_id: string | null;
  linked_investigation_status: string | null;
}

const EMPTY_TICKETS: TicketRow[] = [];

const SEVERITY_LABEL: Record<Severity, string> = {
  critical: 'P0 — Critical',
  high: 'P1 — High',
  medium: 'P2 — Medium',
  low: 'P3 — Low',
};

const SEVERITY_TONE: Record<Severity, string> = {
  critical: 'bg-[#fdebed] text-[#b93841] border border-[#f8c6c9]',
  high: 'bg-[#fdebed] text-[#b93841] border border-[#f8c6c9]',
  medium: 'bg-[#fef7ea] text-[#b27b1c] border border-[#f9e2b6]',
  low: 'bg-ws-bg text-ws-text-muted border border-ws-border',
};

interface KpiCardProps {
  label: string;
  value: ReactNode;
  hint?: string;
  icon: ReactNode;
  tone?: 'default' | 'critical';
}

function KpiCard({ label, value, hint, icon, tone = 'default' }: KpiCardProps) {
  const critical = tone === 'critical' && value !== '0' && value !== '—';
  return (
    <div className="ws-card ws-card-hover flex items-start justify-between p-4">
      <div className="min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-wider text-ws-text-faint">{label}</p>
        <p
          className={`mt-1 truncate text-3xl font-semibold tracking-tight ${
            critical ? 'text-red-600' : 'text-ws-text-primary'
          }`}
        >
          {value}
        </p>
        {hint && (
          <p
            className={`mt-2 inline-flex items-center rounded-ws-sm px-1.5 py-0.5 text-[10px] font-medium ${
              critical
                ? 'bg-red-50 text-red-600'
                : 'bg-ws-bg text-ws-text-muted'
            }`}
          >
            {critical && <AlertTriangle className="mr-1 h-3 w-3" aria-hidden="true" />}
            {hint}
          </p>
        )}
      </div>
      <div
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-ws ${
          critical ? 'bg-red-50 text-red-600' : 'bg-ws-cobalt-light text-ws-cobalt'
        }`}
      >
        {icon}
      </div>
    </div>
  );
}

export function TicketsPage() {
  const [query, setQuery] = useState('');
  const [sourceFilter, setSourceFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [severityFilter, setSeverityFilter] = useState('All');
  const [refreshing, setRefreshing] = useState(false);

  // The queue is the (currently empty) list of tickets known to the backend.
  // Data would arrive from the webhook integration once it is connected.
  const tickets = EMPTY_TICKETS;
  const hasTicketSource = false;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return tickets.filter((t) => {
      if (q && !(`${t.id} ${t.title} ${t.symptoms} ${t.source}`.toLowerCase().includes(q))) return false;
      if (sourceFilter !== 'All' && !t.source.startsWith(sourceFilter)) return false;
      if (statusFilter !== 'All' && t.linked_investigation_status !== statusFilter) return false;
      if (severityFilter !== 'All' && t.severity !== severityFilter) return false;
      return true;
    });
  }, [tickets, query, sourceFilter, statusFilter, severityFilter]);

  const severityCounts = useMemo(() => {
    const counts: Record<Severity, number> = { critical: 0, high: 0, medium: 0, low: 0 };
    for (const t of tickets) counts[t.severity] += 1;
    return counts;
  }, [tickets]);

  const refresh = () => {
    setRefreshing(true);
    // No sync endpoint exists yet; refresh resolves immediately with the same queue.
    setTimeout(() => setRefreshing(false), 400);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-5 p-5 md:p-7">
      {/* Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.14em] text-ws-cobalt">
            Defect Repository
            <span className="text-ws-text-faint normal-case tracking-normal font-mono" aria-hidden="true">/</span>
            <span className="font-mono normal-case tracking-normal text-ws-text-muted">Live Pipeline</span>
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-ws-text-primary md:text-3xl">Tickets</h1>
          <p className="mt-1 text-sm text-ws-text-muted">Browse and manage reported defects across repositories and intake channels.</p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <button type="button" disabled className="ws-btn ws-btn-secondary text-xs opacity-50" title="No ticket data to export in this build">
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </button>
          <Link to="/submit" className="ws-btn ws-btn-primary text-xs">
            <Plus className="h-3.5 w-3.5" />
            + Submit Ticket
          </Link>
        </div>
      </div>

      {/* KPI row */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Active Queue" value={tickets.length} hint={hasTicketSource ? undefined : 'No ticket source connected'} icon={<TicketCheck className="h-4 w-4" />} />
        <KpiCard label="P0 / P1 Critical" value={severityCounts.critical + severityCounts.high} hint={severityCounts.critical + severityCounts.high > 0 ? 'Needs triage' : 'Nothing to triage'} icon={<AlertTriangle className="h-4 w-4" />} tone="critical" />
        <KpiCard label="Linked AI Audits" value="— " hint="Linking rolls out with the ticket connector" icon={<Link2 className="h-4 w-4" />} />
        <KpiCard label="MTTR Average" value="—" hint="Not computed — no resolution data yet" icon={<Timer className="h-4 w-4" />} />
      </div>

      {/* Filter bar */}
      <div className="ws-card p-3">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <Search className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ws-text-faint" aria-hidden="true" />
            <input
              type="search"
              placeholder="Search tickets by title, ID, service, or keywords…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="ws-input ws-input-sm pl-8"
              aria-label="Search tickets"
            />
          </div>
          <div className="grid grid-cols-3 gap-2 lg:w-[420px]">
            <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)} className="ws-input ws-input-sm" aria-label="Filter by source">
              <option>Source: All</option>
              <option>Jira</option>
              <option>GitHub</option>
              <option>Manual</option>
            </select>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="ws-input ws-input-sm" aria-label="Filter by status">
              <option>Status: All</option>
              <option>Running</option>
              <option>Verified</option>
              <option>Blocked</option>
            </select>
            <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="ws-input ws-input-sm" aria-label="Filter by severity">
              <option>Severity: All</option>
              <option value="critical">P0</option>
              <option value="high">P1</option>
              <option value="medium">P2</option>
              <option value="low">P3</option>
            </select>
          </div>
          <button type="button" onClick={refresh} className="ws-btn ws-btn-secondary px-2.5 text-xs" aria-label="Refresh queue">
            <RotateCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
          </button>
        </div>
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-ws-border-subtle pt-2.5">
          <p className="font-mono text-[11px] text-ws-text-muted">
            Showing <span className="font-semibold text-ws-text-primary">{filtered.length}</span> active tickets
            {hasTicketSource ? ' · synced just now' : ' · queue empty in this build'}
          </p>
          <div className="flex items-center gap-3 font-mono text-[11px] text-ws-text-muted">
            <span className="inline-flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-[#d94b54]" /> {severityCounts.critical} Critical</span>
            <span className="inline-flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-ws-cobalt" /> {severityCounts.high} Major</span>
            <span className="inline-flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-ws-text-faint" /> {severityCounts.medium} Medium</span>
          </div>
        </div>
      </div>

      {/* Queue table */}
      <div className="ws-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="ws-table">
            <thead className="bg-ws-bg">
              <tr>
                <th className="whitespace-nowrap">Ticket ID</th>
                <th>Title &amp; Symptoms</th>
                <th>Source</th>
                <th>Severity</th>
                <th>Created</th>
                <th>Linked Investigation</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((t) => (
                <tr key={t.id}>
                  <td>
                    <span className="ws-badge ws-badge-status bg-ws-cobalt-light font-mono text-ws-cobalt">{t.id}</span>
                  </td>
                  <td>
                    <p className="font-medium text-ws-text-primary">{t.title}</p>
                    <p className="truncate text-xs text-ws-text-muted">{t.symptoms}</p>
                  </td>
                  <td className="whitespace-nowrap text-xs">{t.source}</td>
                  <td>
                    <span className={`inline-flex items-center whitespace-nowrap rounded-ws-sm px-2 py-0.5 font-mono text-[10px] font-semibold ${SEVERITY_TONE[t.severity]}`}>
                      <span className="mr-1 h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
                      {SEVERITY_LABEL[t.severity]}
                    </span>
                  </td>
                  <td className="whitespace-nowrap text-xs text-ws-text-muted">{t.created_at}</td>
                  <td>
                    {t.linked_investigation_id ? (
                      <Link to={`/investigations/${t.linked_investigation_id}`} className="ws-badge ws-badge-status bg-ws-cobalt-light font-mono text-ws-cobalt hover:underline">
                        {t.linked_investigation_id.slice(0, 8)}
                      </Link>
                    ) : (
                      <span className="ws-badge ws-badge-status bg-ws-elevated font-mono text-ws-text-faint">Not linked</span>
                    )}
                  </td>
                  <td className="text-right">
                    {t.linked_investigation_id ? (
                      <Link to={`/investigations/${t.linked_investigation_id}`} className="text-xs font-semibold text-ws-cobalt hover:underline">View Investigation</Link>
                    ) : (
                      <Link to="/submit" className="text-xs font-semibold text-ws-cobalt hover:underline">Start Investigation</Link>
                    )}
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="border-b-0">
                    <div className="ws-empty py-10">
                      <div className="flex h-12 w-12 items-center justify-center rounded-ws bg-ws-elevated">
                        <Inbox className="h-6 w-6 text-ws-text-faint" aria-hidden="true" />
                      </div>
                      <h2 className="ws-empty-title">Queue empty — no defect intake endpoint is connected yet</h2>
                      <p className="ws-empty-desc">
                        Ticket ingestion from Jira, GitHub Issues, and Linear is not implemented in this build, so this
                        queue is genuinely empty rather than showing sample incidents. Start an investigation to see it
                        tracked across the workspace, or review connector plans below.
                      </p>
                      <div className="mt-2 flex flex-wrap items-center justify-center gap-2">
                        <Link to="/submit" className="ws-btn ws-btn-primary text-xs">
                          <Plus className="h-3.5 w-3.5" />
                          Start Investigation
                        </Link>
                        <Link to="/investigations" className="ws-btn ws-btn-secondary text-xs">
                          Browse Investigations
                        </Link>
                        <Link to="/integrations" className="ws-btn ws-btn-ghost text-xs">
                          Integration status
                        </Link>
                      </div>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Diagnostic association footer */}
      <div className="ws-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-ws bg-ws-cobalt-light text-ws-cobalt">
            <Workflow className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-ws-text-primary">Automatic Diagnostic Association</h2>
            <p className="mt-0.5 text-xs text-ws-text-muted">
              Planned: incoming tickets from integrated webhooks are clustered against existing telemetry root causes via
              trace links. The webhook endpoint contract exists in the API; ticket parsing and clustering are not wired yet.
            </p>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          <span className="scrollbar-hide font-mono text-[10px] uppercase tracking-wider text-ws-text-faint">Ingestion SLA: <span className="text-ws-text-muted">not measured yet</span></span>
          <Link to="/integrations" className="ws-btn ws-btn-secondary text-xs">
            <ExternalLink className="h-3.5 w-3.5" />
            Webhook Settings
          </Link>
        </div>
      </div>
    </div>
  );
}
