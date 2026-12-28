import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Shield } from 'lucide-react';
import { ApiError } from '@/services/apiClient';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  StatusBadge,
} from '@/components/ui';
import { getRecentInvestigations, getReport, type RecentInvestigation } from '@/services/investigations';
import type { ReportResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';

interface LoadedReport { investigation: RecentInvestigation; report: ReportResponse }

export function ReportsPage() {
  const { activeProject } = useAuth();
  const [reports, setReports] = useState<LoadedReport[]>([]);
  const [pending, setPending] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const [tick, setTick] = useState(0);

  const load = useCallback(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getRecentInvestigations(activeProject?.id)
      .then(async (items) => {
        const results = await Promise.all(items.map(async (investigation) => {
          try { return { investigation, report: await getReport(investigation.id) }; }
          catch { return null; }
        }));
        if (!active) return;
        setReports(results.filter((item): item is LoadedReport => item !== null));
        setPending(items.length - results.filter(Boolean).length);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError({
          code: err instanceof ApiError ? err.code : 'REPORTS_UNAVAILABLE',
          message: err instanceof ApiError ? err.message : 'Unable to load investigation reports.',
        });
        setPending(0);
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [activeProject?.id]);

  useEffect(() => load(), [load, tick]);

  const verified = reports.filter(({ report }) => report.verification_status === 'VERIFIED').length;
  const review = reports.filter(({ report }) => report.review_decision === 'PENDING').length;

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Workspace / Historical Knowledge"
        title="Investigation Reports"
        actions={
          <Button variant="secondary" size="sm" onClick={() => setTick((t) => t + 1)} disabled={loading}>
            Refresh
          </Button>
        }
      />

      <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard label="Reports available" value={loading ? '…' : reports.length} hint="Structured evidence reports from the API" />
        <MetricCard label="Verified" value={loading ? '…' : verified} hint="Verification status VERIFIED" tone="success" />
        <MetricCard label="Awaiting review" value={loading ? '…' : review} hint="Pending human review decisions" tone="warning" />
      </div>

      <div className="mt-4 flex items-start gap-2.5 border-l-4 border-l-accent-green bg-white p-3.5 text-xs text-ink-secondary shadow-soft">
        <Shield className="mt-0.5 h-4 w-4 shrink-0 text-accent-green" aria-hidden />
        <span>Reports separate user-provided facts, hypotheses, unknowns, retrieved history, code locations, and actual test outcomes. Human review remains in control.</span>
      </div>

      {pending > 0 && (
        <div className="mt-4 flex items-center gap-2 border border-[#d9b84a] bg-accent-yellow-soft px-3.5 py-2.5 text-xs text-[#7a5000]">
          <Badge tone="warning">Pending</Badge>
          <span>{pending} tracked report{pending === 1 ? '' : 's'} do not have an available report yet (may still be running or failed).</span>
        </div>
      )}

      {loading ? (
        <div className="mt-5"><LoadingState label="Loading reports" rows={4} /></div>
      ) : error ? (
        <div className="mt-5"><ErrorState code={error.code} message={error.message} onRetry={() => setTick((t) => t + 1)} /></div>
      ) : reports.length ? (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {reports.map(({ investigation, report }) => (
            <Card key={investigation.id} className="flex flex-col">
              <CardContent className="flex-1">
                <h2 className="line-clamp-2 font-headline text-sm font-bold text-ink">
                  {report.bug.title || investigation.title}
                </h2>
                <p className="mt-1 line-clamp-2 text-xs text-ink-muted">{report.bug.description}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  <StatusBadge status={report.verification_status} dot />
                  <StatusBadge status={report.test_outcome} />
                  <StatusBadge status={report.review_decision} />
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                  <div className="border border-border-subtle bg-bg-elevated/40 py-2">
                    <div className="font-headline text-sm font-bold text-ink">{report.hypotheses.length}</div>
                    <div className="bl-label mt-0.5">Hypotheses</div>
                  </div>
                  <div className="border border-border-subtle bg-bg-elevated/40 py-2">
                    <div className="font-headline text-sm font-bold text-ink">{report.history_matches.length + report.code_locations.length}</div>
                    <div className="bl-label mt-0.5">Evidence refs</div>
                  </div>
                  <div className="border border-border-subtle bg-bg-elevated/40 py-2">
                    <div className="truncate px-1 font-mono text-[11px] font-bold text-ink" title={report.policy_version}>{report.policy_version}</div>
                    <div className="bl-label mt-0.5">Policy</div>
                  </div>
                </div>
              </CardContent>
              <CardFooter>
                <span className="font-mono text-[11px] text-ink-muted">{investigation.id.slice(0, 8)}</span>
                <Link to={`/investigations/${investigation.id}/report`} className="inline-flex items-center gap-1 font-headline text-xs font-bold text-accent-green hover:underline">
                  Open evidence report <ArrowRight className="h-3.5 w-3.5" aria-hidden />
                </Link>
              </CardFooter>
            </Card>
          ))}
        </div>
      ) : (
        <div className="mt-5">
          <EmptyState
            icon="assignment"
            title="No reports available"
            body="Reports appear here once an investigation completes and produces structured evidence."
            action={
              <Button variant="primary" size="sm" asChild>
                <Link to="/submit">Submit a bug</Link>
              </Button>
            }
          />
        </div>
      )}
    </div>
  );
}
