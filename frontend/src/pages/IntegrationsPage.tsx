import { Plug, CheckCircle2, XCircle, Clock, ExternalLink, AlertTriangle, Webhook } from 'lucide-react';
import { cn } from '@/lib/utils';

interface Integration {
  id: string;
  name: string;
  description: string;
  logo: string;
  status: 'supported' | 'partial' | 'not_implemented';
  detail: string;
  docs_url: string;
}

const INTEGRATIONS: Integration[] = [
  {
    id: 'github',
    name: 'GitHub (Webhooks)',
    description: 'Receives GitHub issue/PR webhook events and persists them into the retrieval index when configured.',
    logo: 'GH',
    status: 'partial',
    detail: 'Backend endpoint: POST /api/v1/webhooks/github. Requires webhook secret/signature verification and DB configuration. No OAuth UI.',
    docs_url: 'https://docs.github.com/webhooks',
  },
  {
    id: 'jira',
    name: 'Jira (Webhooks)',
    description: 'Receives Jira webhook events and persists them into the retrieval index when configured.',
    logo: 'JR',
    status: 'partial',
    detail: 'Backend endpoint: POST /api/v1/webhooks/jira. Requires webhook configuration. No OAuth/project sync UI.',
    docs_url: 'https://developer.atlassian.com/cloud/jira/platform/webhooks/',
  },
  {
    id: 'confluence',
    name: 'Confluence (Sync Script)',
    description: 'Historical Confluence/RCA-style documents can be indexed via sync scripts for retrieval.',
    logo: 'CF',
    status: 'partial',
    detail: 'Configured via environment variables and scripts/sync_confluence.py. Not manageable from this UI.',
    docs_url: 'https://developer.atlassian.com/cloud/confluence/',
  },
  {
    id: 'prometheus',
    name: 'Prometheus',
    description: 'Metrics query integration for observability evidence. Falls back to explicit simulation mode when not configured.',
    logo: 'PM',
    status: 'partial',
    detail: 'Backend endpoint: GET /api/v1/observability/metrics. Set PROMETHEUS_URL to enable live queries.',
    docs_url: 'https://prometheus.io/docs/prometheus/latest/querying/api/',
  },
  {
    id: 'loki',
    name: 'Loki',
    description: 'Log query integration for observability evidence. Falls back to explicit simulation mode when not configured.',
    logo: 'LK',
    status: 'partial',
    detail: 'Backend endpoint: GET /api/v1/observability/logs. Set LOKI_URL to enable live queries.',
    docs_url: 'https://grafana.com/docs/loki/latest/reference/loki-http-api/',
  },
  {
    id: 'slack',
    name: 'Slack',
    description: 'Notification integration (not implemented).',
    logo: 'SL',
    status: 'not_implemented',
    detail: 'No backend integration implemented.',
    docs_url: 'https://api.slack.com',
  },
];

const statusConfig = {
  supported: { icon: <CheckCircle2 className="w-4 h-4" />, color: 'text-accent-green', label: 'Supported', bg: 'bg-accent-green/10 border-accent-green/25' },
  partial: { icon: <Clock className="w-4 h-4" />, color: 'text-status-needs_review', label: 'Partial / Config Required', bg: 'bg-amber-950/20 border-amber-800/40' },
  not_implemented: { icon: <XCircle className="w-4 h-4" />, color: 'text-text-muted', label: 'Not Implemented', bg: 'bg-bg-elevated border-border' },
};

function IntegrationCard({ integration }: { integration: Integration }) {
  const cfg = statusConfig[integration.status];
  return (
    <div className={cn('rounded-lg border bg-bg-card p-5 flex flex-col gap-4', 'border-border hover:border-border-bright/20 transition-colors')}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-bg-elevated border border-border flex items-center justify-center text-xs font-bold text-text-secondary shrink-0">
            {integration.logo}
          </div>
          <div>
            <h3 className="text-sm font-semibold text-text-primary">{integration.name}</h3>
            <div className={cn('flex items-center gap-1.5 text-[10px] font-medium mt-0.5', cfg.color)}>
              {cfg.icon}
              {cfg.label}
            </div>
          </div>
        </div>
        <a href={integration.docs_url} target="_blank" rel="noopener noreferrer" className="text-text-muted hover:text-accent-green transition-colors" title="Documentation">
          <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>
      <p className="text-xs text-text-secondary leading-relaxed">{integration.description}</p>
      <div className={cn('rounded px-3 py-2 text-xs border', cfg.bg)}>
        <span className={cfg.color}>{integration.detail}</span>
      </div>
    </div>
  );
}

export function IntegrationsPage() {
  return (
    <div className="p-6 max-w-5xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <Plug className="w-5 h-5 text-accent-green" />
            Integrations
          </h1>
          <p className="text-xs text-text-muted mt-0.5">Real integration capabilities exposed by the current BugLens backend.</p>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-md border border-amber-800/40 bg-amber-950/20 px-3 py-2.5 text-[11px] text-amber-300">
        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <span>This page shows honest capability status. BugLens does not claim live OAuth-connected integrations unless they are actually configured. Webhook endpoints exist for Jira/GitHub; observability endpoints support live Prometheus/Loki when configured and explicit simulation mode otherwise.</span>
      </div>

      <div className="rounded-lg border border-border bg-bg-card p-4 text-xs text-text-secondary space-y-2">
        <div className="font-medium text-text-primary flex items-center gap-2"><Webhook className="w-4 h-4 text-accent-green" />Available API endpoints</div>
        <div><code className="text-accent-green">POST /api/v1/webhooks/jira</code> — ingest Jira webhook (signature/config required)</div>
        <div><code className="text-accent-green">POST /api/v1/webhooks/github</code> — ingest GitHub webhook (signature/config required)</div>
        <div><code className="text-accent-green">GET /api/v1/observability/overview</code> — Prometheus/Loki status (live or explicit simulation)</div>
        <div><code className="text-accent-green">POST /api/v1/duplicates/check</code> — duplicate/similarity check with explainable candidates</div>
        <div><code className="text-accent-green">GET /api/v1/risk/project</code> — transparent rule-based release risk</div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {INTEGRATIONS.map((integration) => (
          <IntegrationCard key={integration.id} integration={integration} />
        ))}
      </div>
    </div>
  );
}
