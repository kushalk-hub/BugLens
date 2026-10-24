import { Link } from 'react-router-dom';
import { ArrowLeft, TicketCheck, Search, Bug, ExternalLink } from 'lucide-react';

export function TicketsPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6 p-5 md:p-7">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <Link to="/app" className="mb-3 inline-flex items-center gap-1.5 text-xs font-medium text-ws-cobalt hover:underline">
            <ArrowLeft className="w-3 h-3" />
            Back to Overview
          </Link>
          <p className="text-[10px] font-medium uppercase tracking-wider text-ws-cobalt">BugLens Workspace</p>
          <h1 className="mt-1 text-2xl md:text-3xl font-semibold tracking-tight text-ws-text-primary">Tickets</h1>
          <p className="mt-1 text-sm text-ws-text-muted">Manage and track issues from external sources (Jira, GitHub, Linear).</p>
        </div>
      </div>

      {/* Status Notice */}
      <div className="ws-card p-4 border-ws-border-subtle bg-ws-bg">
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-ws bg-amber-50 flex items-center justify-center shrink-0">
            <TicketCheck className="w-4 h-4 text-amber-600" />
          </div>
          <div>
            <h2 className="font-semibold text-ws-text-primary">Ticket integration not yet connected</h2>
            <p className="mt-1 text-sm text-ws-text-muted">
              The Tickets page is a placeholder for future Jira, GitHub Issues, and Linear integration.
              In this build, ticket ingestion and sync endpoints are not implemented in the backend.
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Link to="/integrations" className="ws-btn ws-btn-secondary text-xs">
                <ExternalLink className="w-3.5 h-3.5" />
                View integration status
              </Link>
              <Link to="/investigations" className="ws-btn ws-btn-ghost text-xs">
                <Search className="w-3.5 h-3.5" />
                Browse investigations
              </Link>
              <Link to="/submit" className="ws-btn ws-btn-primary text-xs">
                <Bug className="w-3.5 h-3.5" />
                New investigation
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Planned Features */}
      <section className="space-y-4">
        <h2 className="text-sm font-semibold text-ws-text-primary">Planned capabilities</h2>
        <div className="grid gap-3 md:grid-cols-2">
          <div className="ws-card ws-card-hover p-4">
            <div className="flex items-center gap-2.5 mb-2">
              <div className="w-8 h-8 rounded-ws bg-blue-50 flex items-center justify-center">
                <ExternalLink className="w-4 h-4 text-blue-600" />
              </div>
              <h3 className="font-medium text-ws-text-primary">Jira Software</h3>
            </div>
            <p className="text-xs text-ws-text-muted">Sync issues, link investigations to tickets, bi-directional status updates.</p>
            <span className="ws-badge ws-badge-status bg-slate-50 text-slate-600 border-slate-100 font-mono">Planned</span>
          </div>
          <div className="ws-card ws-card-hover p-4">
            <div className="flex items-center gap-2.5 mb-2">
              <div className="w-8 h-8 rounded-ws bg-purple-50 flex items-center justify-center">
                <Search className="w-4 h-4 text-purple-600" />
              </div>
              <h3 className="font-medium text-ws-text-primary">GitHub Issues</h3>
            </div>
            <p className="text-xs text-ws-text-muted">Import issues from repositories, auto-link to code locations in investigations.</p>
            <span className="ws-badge ws-badge-status bg-slate-50 text-slate-600 border-slate-100 font-mono">Planned</span>
          </div>
          <div className="ws-card ws-card-hover p-4">
            <div className="flex items-center gap-2.5 mb-2">
              <div className="w-8 h-8 rounded-ws bg-cyan-50 flex items-center justify-center">
                <Bug className="w-4 h-4 text-cyan-600" />
              </div>
              <h3 className="font-medium text-ws-text-primary">Linear</h3>
            </div>
            <p className="text-xs text-ws-text-muted">Fast issue tracking with native Linear API integration.</p>
            <span className="ws-badge ws-badge-status bg-slate-50 text-slate-600 border-slate-100 font-mono">Planned</span>
          </div>
          <div className="ws-card ws-card-hover p-4">
            <div className="flex items-center gap-2.5 mb-2">
              <div className="w-8 h-8 rounded-ws bg-green-50 flex items-center justify-center">
                <TicketCheck className="w-4 h-4 text-green-600" />
              </div>
              <h3 className="font-medium text-ws-text-primary">Webhook receiver</h3>
            </div>
            <p className="text-xs text-ws-text-muted">Generic webhook endpoint for custom ticket sources (contract exists in API).</p>
            <span className="ws-badge ws-badge-status bg-blue-50 text-blue-700 border-blue-100 font-mono">Contract ready</span>
          </div>
        </div>
      </section>

      {/* Honest Disclaimer */}
      <div className="ws-card p-3 border-ws-border-subtle bg-ws-bg">
        <p className="text-[10px] text-ws-text-muted text-center">
          No external issue tracker is connected in this demo. Ticket data shown here would be synthetic.
          <Link to="/landing#ecosystem" className="text-ws-cobalt hover:underline ml-1">See ecosystem status →</Link>
        </p>
      </div>
    </div>
  );
}