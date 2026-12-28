import { Link } from 'react-router-dom';
import { CheckCircle2, Clock, ExternalLink, Webhook, XCircle } from 'lucide-react';
import { PageHeader } from '@/components/light/Panels';
import { Badge, Card, CardContent } from '@/components/ui';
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

const STATUS_META = {
  supported: { icon: CheckCircle2, tone: 'success' as const, label: 'Supported' },
  partial: { icon: Clock, tone: 'warning' as const, label: 'Partial / Config Required' },
  not_implemented: { icon: XCircle, tone: 'neutral' as const, label: 'Not Implemented' },
};

const ENDPOINTS = [
  ['POST /api/v1/webhooks/jira', 'Ingest Jira webhook (signature/config required)'],
  ['POST /api/v1/webhooks/github', 'Ingest GitHub webhook (signature/config required)'],
  ['GET /api/v1/observability/overview', 'Prometheus/Loki status (live or explicit simulation)'],
  ['POST /api/v1/duplicates/check', 'Duplicate/similarity check with explainable candidates'],
  ['GET /api/v1/risk/project', 'Transparent rule-based release risk'],
];

export function IntegrationsPage() {
  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="System / Integrations"
        title="Integrations"
        actions={
          <Link to="/observability" className="font-headline text-xs font-bold text-accent-green hover:underline">
            View live health →
          </Link>
        }
      />

      <div className="mt-5 flex items-start gap-2.5 border-l-4 border-l-[#a36b00] bg-accent-yellow-soft px-3.5 py-3 text-xs text-[#7a5000]">
        <Badge tone="warning">Documented capabilities</Badge>
        <span>
          This page lists backend integration capabilities, not live connection status. BugLens does not claim
          OAuth-connected integrations unless configured; check <Link to="/observability" className="font-bold underline">Monitoring & Logs</Link> for live Prometheus/Loki status.
        </span>
      </div>

      <Card className="mt-5">
        <CardContent>
          <div className="mb-3 flex items-center gap-2 font-headline text-xs font-bold uppercase tracking-wider text-ink">
            <Webhook className="h-4 w-4 text-accent-green" aria-hidden /> Available API endpoints
          </div>
          <ul className="divide-y divide-border-muted font-mono text-[11px]">
            {ENDPOINTS.map(([endpoint, desc]) => (
              <li key={endpoint} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 py-2">
                <code className="font-bold text-accent-green">{endpoint}</code>
                <span className="text-ink-muted">— {desc}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>

      <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {INTEGRATIONS.map((integration) => {
          const cfg = STATUS_META[integration.status];
          const Icon = cfg.icon;
          return (
            <Card key={integration.id} className="flex flex-col">
              <CardContent className="flex flex-1 flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center border border-black bg-bg-elevated font-mono text-xs font-bold text-ink">
                      {integration.logo}
                    </span>
                    <div className="min-w-0">
                      <h2 className="font-headline text-sm font-bold text-ink">{integration.name}</h2>
                      <Badge tone={cfg.tone} className="mt-1"><Icon className="h-3 w-3" aria-hidden /> {cfg.label}</Badge>
                    </div>
                  </div>
                  <a
                    href={integration.docs_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={`${integration.name} documentation`}
                    className="shrink-0 p-1 text-ink-muted hover:text-accent-green"
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden />
                  </a>
                </div>
                <p className="text-xs leading-relaxed text-ink-secondary">{integration.description}</p>
                <p className={cn('mt-auto border-l-2 pl-3 text-[11px] leading-relaxed text-ink-muted', integration.status === 'partial' ? 'border-[#a36b00]' : 'border-border-subtle')}>
                  {integration.detail}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
