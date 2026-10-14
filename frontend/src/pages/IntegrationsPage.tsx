import { Plug, CheckCircle2, XCircle, Clock, ExternalLink, Settings2, AlertTriangle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface Integration {
  id: string;
  name: string;
  description: string;
  logo: string;
  status: 'connected' | 'disconnected' | 'error' | 'pending';
  detail?: string;
  docs_url: string;
  last_sync?: string;
}

const INTEGRATIONS: Integration[] = [
  {
    id: 'github',
    name: 'GitHub',
    description: 'Sync repositories, pull requests, issues, and commits for code intelligence.',
    logo: '🐙',
    status: 'connected',
    detail: 'Connected as @buglens-bot · 5 repos synced',
    docs_url: 'https://docs.github.com',
    last_sync: '2026-10-14T18:00:00Z',
  },
  {
    id: 'jira',
    name: 'Jira',
    description: 'Import bug reports, track issues, and sync investigation status back to Jira.',
    logo: '🔷',
    status: 'connected',
    detail: 'Connected to example.atlassian.net · PAY project',
    docs_url: 'https://developer.atlassian.com/cloud/jira/',
    last_sync: '2026-10-14T17:45:00Z',
  },
  {
    id: 'confluence',
    name: 'Confluence',
    description: 'Index RCA documents, runbooks, and engineering wikis for historical evidence retrieval.',
    logo: '📘',
    status: 'error',
    detail: 'OAuth token expired — reconnect to continue.',
    docs_url: 'https://developer.atlassian.com/cloud/confluence/',
  },
  {
    id: 'slack',
    name: 'Slack',
    description: 'Receive investigation notifications and alerts in Slack channels.',
    logo: '💬',
    status: 'disconnected',
    docs_url: 'https://api.slack.com',
  },
  {
    id: 'pagerduty',
    name: 'PagerDuty',
    description: 'Trigger incidents and escalations based on critical bug findings.',
    logo: '🚨',
    status: 'pending',
    detail: 'Configuration pending — set API key in Settings.',
    docs_url: 'https://developer.pagerduty.com',
  },
  {
    id: 'sentry',
    name: 'Sentry',
    description: 'Import error events and stack traces directly from Sentry issue trackers.',
    logo: '🛡️',
    status: 'disconnected',
    docs_url: 'https://docs.sentry.io',
  },
];

const statusConfig = {
  connected: { icon: <CheckCircle2 className="w-4 h-4" />, color: 'text-accent-green', label: 'Connected', bg: 'bg-accent-green/10 border-accent-green/25' },
  disconnected: { icon: <XCircle className="w-4 h-4" />, color: 'text-text-muted', label: 'Not Connected', bg: 'bg-bg-elevated border-border' },
  error: { icon: <XCircle className="w-4 h-4" />, color: 'text-status-failed', label: 'Error', bg: 'bg-red-950/20 border-red-900/40' },
  pending: { icon: <Clock className="w-4 h-4" />, color: 'text-status-needs_review', label: 'Pending', bg: 'bg-amber-950/20 border-amber-800/40' },
};

function IntegrationCard({ integration }: { integration: Integration }) {
  const cfg = statusConfig[integration.status];
  return (
    <div className={cn(
      'rounded-lg border bg-bg-card p-5 flex flex-col gap-4',
      integration.status === 'error' ? 'border-red-900/40' : 'border-border',
      'hover:border-border-bright/20 transition-colors'
    )}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-bg-elevated border border-border flex items-center justify-center text-xl shrink-0">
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
        <a
          href={integration.docs_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-text-muted hover:text-accent-green transition-colors"
          title="Documentation"
        >
          <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>

      <p className="text-xs text-text-secondary leading-relaxed">{integration.description}</p>

      {integration.detail && (
        <div className={cn('rounded px-3 py-2 text-xs', cfg.bg, 'border')}>
          {integration.status === 'error' && <AlertTriangle className="w-3 h-3 inline mr-1 text-red-400" />}
          <span className={cfg.color}>{integration.detail}</span>
        </div>
      )}

      {integration.last_sync && (
        <p className="text-[10px] text-text-muted">
          Last sync: {new Date(integration.last_sync).toLocaleString()}
        </p>
      )}

      <div className="flex gap-2 mt-auto">
        <button className={cn(
          'flex items-center gap-1.5 text-xs px-3 py-1.5 rounded border transition-colors',
          integration.status === 'connected'
            ? 'text-text-muted border-border hover:border-border-bright/30 hover:text-text-primary'
            : 'text-accent-green border-accent-green/30 bg-accent-green/8 hover:bg-accent-green/15'
        )}>
          <Plug className="w-3 h-3" />
          {integration.status === 'connected' ? 'Reconnect' : 'Connect'}
        </button>
        {integration.status === 'connected' && (
          <button className="flex items-center gap-1.5 text-xs text-text-muted border border-border px-3 py-1.5 rounded hover:text-text-primary hover:border-border-bright/30 transition-colors">
            <Settings2 className="w-3 h-3" />
            Settings
          </button>
        )}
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
          <p className="text-xs text-text-muted mt-0.5">Integration management is not available from the current API.</p>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-md border border-amber-800/40 bg-amber-950/20 px-3 py-2.5 text-[11px] text-amber-300"><AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0"/><span>Preview only: provider states are examples, not live connection status. The backend currently accepts Jira and GitHub webhooks; OAuth setup and sync actions are not exposed.</span></div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {INTEGRATIONS.map((integration) => (
          <IntegrationCard key={integration.id} integration={integration} />
        ))}
      </div>
    </div>
  );
}
