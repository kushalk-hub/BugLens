import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { RefreshCw } from 'lucide-react';
import { ApiError, request } from '@/services/apiClient';
import { PageHeader } from '@/components/light/Panels';
import { useAuth } from '@/contexts/AuthContext';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
} from '@/components/ui';
import { cn } from '@/lib/utils';

// Backend risk payloads include heuristic factor/recommendation objects.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyObj = Record<string, any>;

function categoryTone(category: string): 'danger' | 'warning' | 'success' | 'neutral' {
  if (category === 'high' || category === 'critical') return 'danger';
  if (category === 'medium') return 'warning';
  if (category === 'low') return 'success';
  return 'neutral';
}

export function ReleaseRiskPage() {
  const { activeProject } = useAuth();
  const [data, setData] = useState<AnyObj | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const load = useCallback(() => {
    let active = true;
    setLoading(true);
    setError(null);
    const suffix = activeProject?.id ? `?project_id=${encodeURIComponent(activeProject.id)}` : '';
    request<AnyObj>(`/risk/project${suffix}`)
      .then((res) => { if (active) setData(res); })
      .catch((e: unknown) => {
        if (active) setError(e instanceof ApiError ? `${e.code}: ${e.message}` : e instanceof Error ? e.message : String(e));
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [activeProject?.id]);

  useEffect(() => load(), [load, tick]);

  const investigations: AnyObj[] = data?.investigations ?? [];

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Engineering / Release Risk"
        title="Release Risk Assessment"
        actions={
          <Button variant="secondary" size="sm" onClick={() => setTick((t) => t + 1)} disabled={loading}>
            <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} aria-hidden /> Refresh
          </Button>
        }
      />

      <div className="mt-5 flex items-start gap-2.5 border-l-4 border-l-[#a36b00] bg-accent-yellow-soft px-3.5 py-3 text-xs text-[#7a5000]">
        <Badge tone="warning">Heuristic</Badge>
        <span>{data?.disclaimer || 'This score is a transparent rule-based heuristic derived from recorded investigation evidence. It is not a statistical probability of failure.'}</span>
      </div>

      {loading && <div className="mt-5"><LoadingState label="Loading risk assessment" rows={3} /></div>}
      {error && <div className="mt-5"><ErrorState code="RISK_UNAVAILABLE" message={error} onRetry={() => setTick((t) => t + 1)} /></div>}

      {!loading && !error && data && (
        <>
          <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard
              label="Project risk score"
              value={data.score ?? '—'}
              hint={data.method ? `Method: ${data.method}` : undefined}
              tone={categoryTone(data.category)}
            />
            <MetricCard label="Risk category" value={<span className="text-lg capitalize">{data.category ?? '—'}</span>} hint={data.generated_at ? `Generated ${data.generated_at}` : undefined} />
            <MetricCard label="Investigations" value={data.investigation_count ?? 0} hint="Recorded investigations" />
            <MetricCard label="High risk" value={data.high_risk_count ?? 0} hint="Investigations in high-risk category" tone="danger" />
          </div>

          <div className="mt-6">
            <h2 className="bl-label mb-2">Investigation risk breakdown</h2>
            {investigations.length ? (
              <div className="grid gap-4 lg:grid-cols-2">
                {investigations.map((inv: AnyObj) => (
                  <Card key={inv.investigation_id}>
                    <CardHeader className="bg-bg-elevated/40">
                      <div className="flex min-w-0 items-start justify-between gap-3">
                        <CardTitle
                          title={
                            <Link to={`/investigations/${inv.investigation_id}`} className="hover:underline">
                              {inv.title || inv.investigation_id}
                            </Link>
                          }
                          subtitle={`${inv.status ?? '—'} · verification=${inv.verification_status || 'none'}`}
                        />
                        <span className="flex shrink-0 items-center gap-2">
                          <span className="font-mono text-sm font-bold tabular-nums text-ink">{inv.score}</span>
                          <Badge tone={categoryTone(inv.category)}>{inv.category}</Badge>
                        </span>
                      </div>
                    </CardHeader>
                    <CardContent className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <p className="bl-label mb-1.5">Factors</p>
                        <ul className="space-y-1 text-xs text-ink-secondary">
                          {(inv.factors ?? []).map((f: AnyObj, i: number) => (
                            <li key={i} className="flex gap-1.5">
                              <span className="shrink-0 font-mono font-bold text-ink">{f.weight > 0 ? `+${f.weight}` : f.weight}</span>
                              <span>{f.evidence}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <p className="bl-label mb-1.5">Recommendations</p>
                        <ul className="list-disc space-y-1 pl-4 text-xs text-ink-secondary">
                          {(inv.recommendations ?? []).map((r: string, i: number) => <li key={i}>{r}</li>)}
                        </ul>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <EmptyState icon="gavel" title="No investigations to assess" body="Submit a bug to generate rule-based risk assessments." />
            )}
          </div>
        </>
      )}
    </div>
  );
}
