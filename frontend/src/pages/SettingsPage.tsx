import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Key, RefreshCw, Settings, ShieldCheck } from 'lucide-react';
import { getHealth } from '@/services/investigations';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
  ErrorState,
  Field,
  Input,
  LoadingState,
  StatusBadge,
} from '@/components/ui';

type Health = Awaited<ReturnType<typeof getHealth>>;

const EXPECTED_LOCAL_DEFAULTS: Array<[string, string]> = [
  ['LLM_PROVIDER=local', 'Use the local GPT-2 provider'],
  ['LLM_MODEL=gpt2', 'Model identifier for telemetry'],
  ['GPT2_MODEL_PATH=…', 'Absolute path to the existing local GPT-2 snapshot'],
  ['GPT2_DEVICE=cpu', 'Inference device (CPU default)'],
  ['PROMETHEUS_URL=…', 'Enable live Prometheus queries'],
  ['LOKI_URL=…', 'Enable live Loki log queries'],
];

const HEALTH_MEANING: Record<Health['status'], string> = {
  ok: 'Operational — the backend health check reports ok.',
  degraded: 'Degraded — the backend is reachable but reports reduced capability.',
  down: 'Down — the backend reports an unhealthy or unavailable state.',
};

export function SettingsPage() {
  const apiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState('');
  const [checking, setChecking] = useState(true);

  const refreshHealth = useCallback(() => {
    let active = true;
    setChecking(true);
    setHealthError('');
    getHealth()
      .then((value) => { if (active) setHealth(value); })
      .catch((error: unknown) => {
        if (active) setHealthError(error instanceof Error ? error.message : String(error));
      })
      .finally(() => { if (active) setChecking(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => refreshHealth(), [refreshHealth]);

  return (
    <div className="mx-auto w-full max-w-4xl flex-1 space-y-5 p-5 md:p-7">
      <div className="border-b border-border-subtle pb-4">
        <p className="bl-label">BugLens / Workspace</p>
        <h1 className="mt-1 flex items-center gap-2 font-headline text-2xl font-extrabold tracking-tight text-ink">
          <Settings className="h-5 w-5 text-accent-green" />
          Settings
        </h1>
        <p className="mt-1 text-xs text-ink-muted">Configure BugLens platform and integrations.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle
            title="Live backend status"
            subtitle="Queried from GET /api/v1/health when this page loads or is refreshed."
          />
          <div className="flex items-center gap-2">
            {health && !healthError && <StatusBadge status={health.status} dot />}
            <Button variant="secondary" size="xs" onClick={refreshHealth} disabled={checking}>
              <RefreshCw className="h-3.5 w-3.5" />
              {health || healthError ? 'Refresh' : 'Retry'}
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="API base URL" hint="Configured via VITE_API_BASE_URL" htmlFor="settings-api-base">
              <Input id="settings-api-base" readOnly value={apiBase} className="font-mono text-xs" />
            </Field>
            <Field label="Health endpoint" hint="GET /api/v1/health">
              {(id) => (
                <div id={id} className="flex items-center gap-2">
                  <StatusBadge
                    status={healthError ? 'down' : health ? health.status : 'pending'}
                    label={healthError ? 'UNAVAILABLE' : health ? health.status.toUpperCase() : 'CHECKING…'}
                    dot
                  />
                </div>
              )}
            </Field>
            <Field label="Database" hint="Reported by backend health check" htmlFor="settings-db">
              <Input id="settings-db" readOnly value={health?.components.database ?? '—'} className="font-mono text-xs" />
            </Field>
            <Field label="Local LLM" hint="Primary provider: local GPT-2 (no cloud fallback)" htmlFor="settings-llm">
              <Input id="settings-llm" readOnly value={health?.components.llm ?? '—'} className="font-mono text-xs" />
            </Field>
          </div>

          {checking && !health && (
            <LoadingState label="Checking backend health…" rows={2} />
          )}

          {healthError && (
            <ErrorState code="Health check failed" message={healthError} onRetry={refreshHealth} />
          )}

          {health && !healthError && (
            <div className="flex items-start gap-2 border border-border-subtle bg-bg-elevated/40 px-3 py-2 text-xs text-ink-secondary">
              <span
                aria-hidden
                className={
                  health.status === 'ok'
                    ? 'mt-1.5 h-2 w-2 shrink-0 rounded-full bg-accent-green'
                    : health.status === 'degraded'
                      ? 'mt-1.5 h-2 w-2 shrink-0 rounded-full bg-accent-yellow'
                      : 'mt-1.5 h-2 w-2 shrink-0 rounded-full bg-accent-red'
                }
              />
              <span>{HEALTH_MEANING[health.status]}</span>
            </div>
          )}
        </CardContent>
        <CardFooter className="font-mono text-[11px] text-ink-muted">
          <span>
            {health && !healthError
              ? `Backend version ${health.version} · checked ${health.time}`
              : 'No health response recorded yet.'}
          </span>
          <Button asChild variant="ghost" size="xs">
            <Link to="/observability">
              Live observability <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </CardFooter>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle
            title="Expected local configuration (defaults)"
            subtitle="Reference defaults for a local setup — not a live read of server configuration."
          />
          <Badge tone="warning">Defaults only</Badge>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-start gap-2 border border-border-subtle bg-accent-yellow-soft/60 px-3 py-2.5 text-xs text-ink-secondary">
            <Key className="mt-0.5 h-4 w-4 shrink-0 text-ink" />
            <span>
              Secrets, model paths, and service URLs are configured in <code className="font-mono">.env</code>{' '}
              on the server. This UI never exposes API keys or claims a credential is set without a
              backend status endpoint.
            </span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {EXPECTED_LOCAL_DEFAULTS.map(([envVar, detail]) => (
              <div key={envVar} className="border border-border-subtle bg-bg-elevated/40 px-2.5 py-2">
                <code className="font-mono text-xs font-bold text-ink">{envVar}</code>
                <p className="mt-0.5 text-[11px] text-ink-muted">{detail}</p>
              </div>
            ))}
          </div>
        </CardContent>
        <CardFooter>
          <span className="text-ink-muted">For live Prometheus/Loki mode, check Observability.</span>
          <Button asChild variant="ghost" size="xs">
            <Link to="/integrations">
              View documented integrations <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </CardFooter>
      </Card>

      <Card>
        <CardContent className="flex items-start gap-2.5 py-3.5">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-accent-green" />
          <p className="text-xs text-ink-secondary">
            <span className="font-bold text-ink">Human approval remains mandatory</span> before
            applying fixes. BugLens never auto-merges code or fabricates verification results.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
