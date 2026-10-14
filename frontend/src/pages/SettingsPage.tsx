import { Settings, Key, Globe, Bell, Shield, Database, Save, Info } from 'lucide-react';
import { useState } from 'react';
import { cn } from '@/lib/utils';

type Tab = 'general' | 'api' | 'notifications' | 'security' | 'advanced';

const TABS: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: 'general', label: 'General', icon: <Settings className="w-3.5 h-3.5" /> },
  { id: 'api', label: 'API Keys', icon: <Key className="w-3.5 h-3.5" /> },
  { id: 'notifications', label: 'Notifications', icon: <Bell className="w-3.5 h-3.5" /> },
  { id: 'security', label: 'Security', icon: <Shield className="w-3.5 h-3.5" /> },
  { id: 'advanced', label: 'Advanced', icon: <Database className="w-3.5 h-3.5" /> },
];

function SettingRow({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-4 border-b border-border last:border-0">
      <div>
        <div className="text-sm text-text-primary">{label}</div>
        {hint && <div className="text-xs text-text-muted mt-0.5">{hint}</div>}
      </div>
      <div className="shrink-0">{children}</div>
    </div>
  );
}

function Toggle({ checked, onChange, id }: { checked: boolean; onChange: (v: boolean) => void; id: string }) {
  return (
    <button
      id={id}
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={cn(
        'relative inline-flex w-10 h-5 rounded-full border transition-all',
        checked ? 'bg-accent-green border-accent-green' : 'bg-bg-elevated border-border'
      )}
    >
      <span className={cn(
        'absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform duration-200',
        checked ? 'translate-x-5' : 'translate-x-0.5'
      )} />
    </button>
  );
}

function GeneralTab() {
  const apiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';
  const [polling, setPolling] = useState(true);
  const [analytics, setAnalytics] = useState(false);

  return (
    <div className="space-y-0">
      <SettingRow label="API Base URL" hint="Read from VITE_API_BASE_URL environment variable.">
        <div className="flex items-center gap-2">
          <Globe className="w-3.5 h-3.5 text-text-muted" />
          <code className="text-xs font-mono text-accent-green bg-bg-base border border-border rounded px-2 py-1">
            {apiBase}
          </code>
        </div>
      </SettingRow>
      <SettingRow label="Live Polling" hint="Automatically poll investigation status every 1.5 seconds.">
        <Toggle id="polling-toggle" checked={polling} onChange={setPolling} />
      </SettingRow>
      <SettingRow label="Anonymous Analytics" hint="Help improve BugLens by sending anonymous usage data.">
        <Toggle id="analytics-toggle" checked={analytics} onChange={setAnalytics} />
      </SettingRow>
    </div>
  );
}

function ApiKeysTab() {
  const [showKey, setShowKey] = useState(false);
  return (
    <div className="space-y-4">
      <div className="flex items-start gap-2 rounded border border-border bg-bg-base p-3 text-xs text-text-secondary">
        <Info className="w-3.5 h-3.5 mt-0.5 shrink-0 text-accent-green" />
        API keys are configured server-side via environment variables. This UI shows connection status only.
        Do not paste secrets here.
      </div>
      <div className="space-y-0">
        {[
          { label: 'OpenRouter API Key', env: 'OPENROUTER_API_KEY', set: true },
          { label: 'GitHub Token', env: 'GITHUB_TOKEN', set: true },
          { label: 'Jira API Token', env: 'JIRA_API_TOKEN', set: true },
          { label: 'Confluence Token', env: 'CONFLUENCE_API_TOKEN', set: false },
        ].map((k) => (
          <SettingRow key={k.env} label={k.label} hint={`Env: ${k.env}`}>
            <div className="flex items-center gap-2">
              <span className={cn(
                'text-[10px] font-medium px-2 py-0.5 rounded-full border',
                k.set ? 'text-accent-green bg-accent-green/10 border-accent-green/30' : 'text-text-muted bg-bg-elevated border-border'
              )}>
                {k.set ? 'Set' : 'Not set'}
              </span>
              {k.set && (
                <button
                  onClick={() => setShowKey(!showKey)}
                  className="text-[10px] text-text-muted hover:text-text-primary transition-colors"
                >
                  {showKey ? '••••••••' : '••••••••'}
                </button>
              )}
            </div>
          </SettingRow>
        ))}
      </div>
    </div>
  );
}

function NotificationsTab() {
  const [settings, setSettings] = useState({
    complete: true,
    failed: true,
    review: true,
    email: false,
  });
  const toggle = (key: keyof typeof settings) => setSettings((p) => ({ ...p, [key]: !p[key] }));
  return (
    <div className="space-y-0">
      <SettingRow label="Investigation Completed" hint="Notify when an investigation finishes.">
        <Toggle id="notif-complete" checked={settings.complete} onChange={() => toggle('complete')} />
      </SettingRow>
      <SettingRow label="Investigation Failed" hint="Notify when an investigation fails or is blocked.">
        <Toggle id="notif-failed" checked={settings.failed} onChange={() => toggle('failed')} />
      </SettingRow>
      <SettingRow label="Human Review Required" hint="Notify when a report requires human review.">
        <Toggle id="notif-review" checked={settings.review} onChange={() => toggle('review')} />
      </SettingRow>
      <SettingRow label="Email Notifications" hint="Send email summaries (Slack integration required).">
        <Toggle id="notif-email" checked={settings.email} onChange={() => toggle('email')} />
      </SettingRow>
    </div>
  );
}

function SecurityTab() {
  return (
    <div className="space-y-4">
      <div className="flex items-start gap-2 rounded border border-border bg-bg-base p-3 text-xs text-text-secondary">
        <Shield className="w-3.5 h-3.5 mt-0.5 shrink-0 text-accent-green" />
        Authentication is managed by the backend. This frontend does not implement login or session management in the demo.
      </div>
      <div className="space-y-0">
        <SettingRow label="Authentication" hint="Login and session management.">
          <span className="text-[10px] text-amber-400 bg-amber-950/30 border border-amber-800/40 px-2 py-0.5 rounded-full">Not configured</span>
        </SettingRow>
        <SettingRow label="Prompt injection protection" hint="Backend sanitises all untrusted content.">
          <span className="text-[10px] text-accent-green bg-accent-green/10 border border-accent-green/30 px-2 py-0.5 rounded-full">Active (backend)</span>
        </SettingRow>
        <SettingRow label="Sandbox isolation" hint="Test execution runs in a restricted container.">
          <span className="text-[10px] text-accent-green bg-accent-green/10 border border-accent-green/30 px-2 py-0.5 rounded-full">Active (Docker)</span>
        </SettingRow>
      </div>
    </div>
  );
}

function AdvancedTab() {
  return (
    <div className="space-y-4">
      <div className="flex items-start gap-2 rounded border border-border bg-bg-base p-3 text-xs text-text-secondary">
        <Info className="w-3.5 h-3.5 mt-0.5 shrink-0 text-accent-green" />
        Advanced settings are managed via backend environment variables and configuration files.
      </div>
      <div className="space-y-0">
        <SettingRow label="LLM Provider" hint="OPENROUTER_BASE_URL or GOOGLE_API_KEY.">
          <code className="text-xs font-mono text-accent-green bg-bg-base border border-border rounded px-2 py-1">OpenRouter</code>
        </SettingRow>
        <SettingRow label="Embedding Model" hint="Used for semantic similarity search.">
          <code className="text-xs font-mono text-accent-green bg-bg-base border border-border rounded px-2 py-1">BGE-M3</code>
        </SettingRow>
        <SettingRow label="Vector Store" hint="PostgreSQL with pgvector extension.">
          <code className="text-xs font-mono text-accent-green bg-bg-base border border-border rounded px-2 py-1">pgvector</code>
        </SettingRow>
        <SettingRow label="Policy Version" hint="Verification policy applied to investigations.">
          <code className="text-xs font-mono text-accent-green bg-bg-base border border-border rounded px-2 py-1">v1</code>
        </SettingRow>
      </div>
    </div>
  );
}

const tabContent: Record<Tab, React.ReactNode> = {
  general: <GeneralTab />,
  api: <ApiKeysTab />,
  notifications: <NotificationsTab />,
  security: <SecurityTab />,
  advanced: <AdvancedTab />,
};

export function SettingsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('general');

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-5 animate-fade-in">
      <div>
        <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
          <Settings className="w-5 h-5 text-accent-green" />
          Settings
        </h1>
        <p className="text-xs text-text-muted mt-0.5">Configure BugLens platform and integrations.</p>
      </div>

      <div className="flex flex-col sm:flex-row gap-4">
        {/* Sidebar tabs */}
        <nav className="sm:w-40 shrink-0 space-y-0.5">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                'w-full flex items-center gap-2 px-3 py-2 rounded text-xs font-medium transition-colors text-left',
                activeTab === tab.id
                  ? 'bg-accent-green/10 text-accent-green border border-accent-green/25'
                  : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover border border-transparent'
              )}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </nav>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="rounded-lg border border-border bg-bg-card px-5 py-4">
            {tabContent[activeTab]}
          </div>
          <div className="mt-3 flex justify-end">
            <button className="flex items-center gap-1.5 text-xs bg-accent-green text-bg-base px-4 py-2 rounded font-semibold hover:bg-accent-green-dim shadow-glow-green-sm transition-all">
              <Save className="w-3.5 h-3.5" />
              Save Changes
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
