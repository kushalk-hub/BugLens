import { Plug, XCircle, ExternalLink, AlertTriangle } from 'lucide-react';

interface Integration {
  id: string;
  name: string;
  description: string;
  logo: string;
  docs_url: string;
}

const INTEGRATIONS: Integration[] = [
  {
    id: 'github',
    name: 'GitHub',
    description: 'Sync repositories, pull requests, issues, and commits for code intelligence.',
    logo: '🐙',
    docs_url: 'https://docs.github.com',
  },
  {
    id: 'jira',
    name: 'Jira',
    description: 'Import bug reports, track issues, and sync investigation status back to Jira.',
    logo: '🔷',
    docs_url: 'https://developer.atlassian.com/cloud/jira/',
  },
  {
    id: 'confluence',
    name: 'Confluence',
    description: 'Index RCA documents, runbooks, and engineering wikis for historical evidence retrieval.',
    logo: '📘',
    docs_url: 'https://developer.atlassian.com/cloud/confluence/',
  },
  {
    id: 'slack',
    name: 'Slack',
    description: 'Receive investigation notifications and alerts in Slack channels.',
    logo: '💬',
    docs_url: 'https://api.slack.com',
  },
  {
    id: 'pagerduty',
    name: 'PagerDuty',
    description: 'Trigger incidents and escalations based on critical bug findings.',
    logo: '🚨',
    docs_url: 'https://developer.pagerduty.com',
  },
  {
    id: 'sentry',
    name: 'Sentry',
    description: 'Import error events and stack traces directly from Sentry issue trackers.',
    logo: '🛡️',
    docs_url: 'https://docs.sentry.io',
  },
];

function IntegrationCard({ integration }: { integration: Integration }) {
  return (
    <div className="rounded-lg border border-border bg-bg-card p-5 flex flex-col gap-4 hover:border-border-bright/20 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-bg-elevated border border-border flex items-center justify-center text-xl shrink-0">
            {integration.logo}
          </div>
          <div>
            <h3 className="text-sm font-semibold text-text-primary">{integration.name}</h3>
            <div className="flex items-center gap-1.5 text-[10px] font-medium mt-0.5 text-text-muted">
              <XCircle className="w-4 h-4" />
              Not connected in demo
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

      <div className="flex gap-2 mt-auto">
        <button
          type="button"
          disabled
          title="OAuth setup is not exposed in this demo build"
          className="flex cursor-not-allowed items-center gap-1.5 text-xs px-3 py-1.5 rounded border border-border text-text-muted opacity-60"
        >
          <Plug className="w-3 h-3" />
          Connect (unavailable)
        </button>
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

      <div className="flex items-start gap-2 rounded-md border border-amber-800/40 bg-amber-950/20 px-3 py-2.5 text-[11px] text-amber-300"><AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0"/><span>OAuth setup and sync actions are not exposed in this demo build. The backend accepts Jira and GitHub webhooks; no provider is connected here.</span></div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {INTEGRATIONS.map((integration) => (
          <IntegrationCard key={integration.id} integration={integration} />
        ))}
      </div>
    </div>
  );
}
