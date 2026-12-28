import { useParams, Link } from 'react-router-dom';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, Copy, FileBarChart2, RefreshCw } from 'lucide-react';
import { useInvestigation } from '@/hooks/useInvestigation';
import { PageHeader } from '@/components/light/Panels';
import { StageProcessView, type DisplayStage } from '@/components/process/StageProcessView';
import {
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  LoadingState,
  StatusBadge,
} from '@/components/ui';
import {
  getRememberedInvestigations,
  getReport,
  getGraphifyUrl,
  getGraphifyMeta,
  probeGraphify,
} from '@/services/investigations';
import { buildStepTimeline } from '@/services/reportAggregation';
import { ApiError } from '@/services/apiClient';
import {
  mapStepsToStages,
  type GraphifyState,
  type StageState,
} from '@/services/stageMapping';
import type { ReviewDecision, StepStatus, VerificationStatus } from '@/types';
import { cn } from '@/lib/utils';

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text).catch(() => {});
}

function formatDateTime(iso: string) {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

function formatDuration(started: string | null, finished: string | null): string | null {
  if (!started || !finished) return null;
  const ms = new Date(finished).getTime() - new Date(started).getTime();
  if (Number.isNaN(ms) || ms < 0) return null;
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function formatElapsed(sinceIso: string): string {
  const ms = Date.now() - new Date(sinceIso).getTime();
  if (Number.isNaN(ms) || ms < 0) return '—';
  const s = Math.floor(ms / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}m ${String(s % 60).padStart(2, '0')}s elapsed`;
}

interface ReportMeta {
  ready: boolean;
  hypotheses: number;
  testRuns: number;
  testRunnerError: string | null;
  limitations: string[];
  locations: number;
  history: number;
  graphFiles: number | null;
  graphSymbols: number | null;
  graphEdges: number | null;
  verificationStatus: VerificationStatus | null;
  reviewDecision: ReviewDecision | null;
}

const INITIAL_META: ReportMeta = {
  ready: false,
  hypotheses: 0,
  testRuns: 0,
  testRunnerError: null,
  limitations: [],
  locations: 0,
  history: 0,
  graphFiles: null,
  graphSymbols: null,
  graphEdges: null,
  verificationStatus: null,
  reviewDecision: null,
};

const STAGE_TITLES: Record<string, string> = {
  submit: 'Bug Submission',
  retrieve: 'Historical Retrieval',
  duplicate: 'Duplicate Detection',
  localize: 'Code Analysis',
  graph: 'Graphify Impact Analysis',
  plan: 'Preliminary GPT-2 Draft',
  report: 'Fix Proposal & Evidence Report',
  verification: 'Verification',
  review: 'Human Review',
};

function StageInspector({
  stage,
  meta,
  timeline,
  investigationId,
  onClose,
}: {
  stage: DisplayStage;
  meta: ReportMeta;
  timeline: ReturnType<typeof buildStepTimeline>;
  investigationId: string;
  onClose: () => void;
}) {
  const src = stage.sourceStep;
  const duration = formatDuration(src?.started_at ?? null, src?.finished_at ?? null);

  let evidence: string;
  if (stage.detail) {
    evidence = stage.detail;
  } else if (stage.id === 'submit') {
    evidence = 'Created via POST /investigations (201).';
  } else if (stage.id === 'graph') {
    if (meta.graphFiles !== null) {
      evidence = `${meta.graphFiles} files · ${meta.graphSymbols} symbols · ${meta.graphEdges} edges (graphify meta).`;
    } else {
      evidence = stage.status === 'DONE' ? 'Graphify artifact available.' : 'Graph generation pending.';
    }
  } else if (stage.id === 'plan') {
    evidence = meta.ready ? `${meta.hypotheses} hypotheses in report.` : 'Hypotheses pending.';
  } else if (stage.id === 'tests') {
    evidence = meta.testRunnerError ?? (meta.ready || meta.testRuns > 0
      ? `${meta.testRuns} test runs recorded.`
      : 'No details available yet.');
  } else if (stage.id === 'report') {
    evidence = meta.ready ? 'Report ready.' : 'Report locked until ready.';
  } else {
    evidence = 'No details available yet.';
  }

  return (
    <Card strong>
      <CardHeader className="bg-bg-elevated/40">
        <div className="flex min-w-0 items-start justify-between gap-3">
          <CardTitle
            title={STAGE_TITLES[stage.id] ?? stage.label}
            subtitle={src?.name && src.name !== stage.label ? `Backend step: ${src.name}` : undefined}
          />
          <StatusBadge status={stage.status} dot />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-xs leading-relaxed text-ink-secondary">
          {stage.detail ?? 'No additional details reported by the backend for this stage.'}
        </p>

        <div className="divide-y divide-border-subtle border border-border-subtle bg-bg-elevated/30 font-mono text-xs">
          {[
            ['Started', src?.started_at ? formatDateTime(src.started_at) : '—'],
            ['Finished', src?.finished_at ? formatDateTime(src.finished_at) : src ? 'In progress…' : '—'],
            ['Duration', duration ?? '—'],
            ['Evidence', evidence],
            ['Evidence total', String(meta.hypotheses + meta.locations + meta.testRuns + meta.history)],
          ].map(([label, value]) => (
            <div key={label} className="flex flex-wrap items-start justify-between gap-2 px-3 py-2">
              <span className="bl-label">{label}</span>
              <span className={cn('min-w-0 break-words text-right font-semibold text-ink', label === 'Evidence' && 'text-accent-green')}>
                {value}
              </span>
            </div>
          ))}
        </div>

        {timeline.length > 0 && (
          <div className="border border-border-subtle bg-white p-3">
            <h3 className="bl-label mb-2">Step timeline</h3>
            <ul className="space-y-1 font-mono text-[11px] text-ink-secondary">
              {timeline.map((e, i) => (
                <li key={`${e.at}-${i}`} className="flex gap-2">
                  <span className="shrink-0 text-ink">{new Date(e.at).toLocaleTimeString()}</span>
                  <span className={e.kind === 'error' ? 'font-semibold text-accent-red' : ''}>{e.label}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {src?.error && (
          <div role="alert" className="border-2 border-[#e8a39d] bg-accent-red-soft p-3 font-mono text-xs font-semibold text-accent-red">
            {src.error}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle pt-3">
          {stage.id === 'graph' && stage.status === 'DONE' ? (
            <Link to={`/investigations/${investigationId}/report#repository-graph`} className="font-mono text-xs font-bold text-accent-green hover:underline">
              Open repository graph in report →
            </Link>
          ) : <span />}
          <Button variant="secondary" size="sm" onClick={onClose}>Close</Button>
        </div>
      </CardContent>
    </Card>
  );
}

function verificationStageStatus(value: VerificationStatus | null): StepStatus {
  if (!value) return 'PENDING';
  if (value === 'VERIFIED') return 'DONE';
  if (value === 'NEEDS_REVIEW') return 'RUNNING';
  return 'FAILED';
}

function reviewStageStatus(value: ReviewDecision | null): StepStatus {
  if (!value || value === 'PENDING') return 'PENDING';
  if (value === 'APPROVED') return 'DONE';
  return 'FAILED';
}

export function InvestigationPage() {
  const { id } = useParams<{ id: string }>();
  const investigationId = id ?? '';
  const { data, error, loading, refresh } = useInvestigation(investigationId);
  const [reportTitle, setReportTitle] = useState('');
  const [selected, setSelected] = useState<string | null>(null);
  const [meta, setMeta] = useState<ReportMeta>(INITIAL_META);
  const [graphify, setGraphify] = useState<GraphifyState>('pending');
  const [graphifyError, setGraphifyError] = useState<string | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  useEffect(() => {
    setReportTitle(getRememberedInvestigations().find((item) => item.id === investigationId)?.title ?? '');
    setSelected(null);
    setMeta(INITIAL_META);
    setGraphify('pending');
    setGraphifyError(null);
  }, [investigationId]);

  const isTerminal = data ? data.status !== 'RUNNING' && data.status !== 'PENDING' : false;
  const statusKey = data?.status ?? null;

  useEffect(() => {
    if (!investigationId || !statusKey || !isTerminal) return;
    let cancelled = false;
    getReport(investigationId)
      .then((report) => {
        if (cancelled || !mountedRef.current) return;
        const runnerError = report.test_runs.find((r) => r.error)?.error ?? null;
        setMeta((prev) => ({
          ...prev,
          ready: true,
          hypotheses: report.hypotheses.length,
          testRuns: report.test_runs.length,
          testRunnerError: runnerError,
          limitations: report.limitations,
          locations: report.code_locations.length,
          history: report.history_matches.length,
          verificationStatus: report.verification_status,
          reviewDecision: report.review_decision,
        }));
        const graphLim = report.limitations.find((l) => l.toLowerCase().startsWith('graphify:'));
        if (graphLim) {
          setGraphify('failed');
          setGraphifyError(graphLim);
        }
      })
      .catch((err: unknown) => {
        if (cancelled || !mountedRef.current) return;
        if (err instanceof ApiError && (err.status === 409 || err.status === 404)) {
          setMeta((m) => ({ ...m, ready: false }));
        }
      });
    return () => { cancelled = true; };
  }, [investigationId, statusKey, isTerminal]);

  useEffect(() => {
    if (!isTerminal || !investigationId) return;
    let cancelled = false;
    getGraphifyMeta(investigationId)
      .then((m) => {
        if (cancelled || !mountedRef.current) return;
        setMeta((prev) => ({
          ...prev,
          graphFiles: m.available ? m.files : prev.graphFiles,
          graphSymbols: m.available ? m.symbols : prev.graphSymbols,
          graphEdges: m.available ? m.edges : prev.graphEdges,
        }));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [isTerminal, investigationId]);

  useEffect(() => {
    if (!investigationId) return;
    let active = true;
    probeGraphify(getGraphifyUrl(investigationId), 150_000)
      .then((res) => {
        if (!active) return;
        const ct = res.headers.get('content-type') ?? '';
        if (res.ok && ct.includes('text/html')) setGraphify('ready');
        else if (!res.ok) {
          setGraphify('failed');
          setGraphifyError(`Graphify unavailable (HTTP ${res.status}).`);
        }
      })
      .catch(() => {
        if (active) setGraphify((g) => (g === 'ready' ? g : 'pending'));
      });
    return () => { active = false; };
  }, [investigationId]);

  if (loading && !data) {
    return (
      <div className="mx-auto w-full max-w-5xl flex-1 p-6">
        <LoadingState label="Loading investigation" rows={5} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto w-full max-w-3xl flex-1 p-6">
        <Link to="/investigations" className="mb-4 inline-flex items-center gap-1.5 font-headline text-xs font-bold text-ink-muted hover:text-ink">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Back to investigations
        </Link>
        <ErrorState code={error.code} message={error.message} onRetry={refresh} />
        {error.status === 404 && (
          <p className="mt-3 text-xs text-ink-muted">Investigation not found. Check the ID and try again.</p>
        )}
      </div>
    );
  }

  if (!data) return null;

  const doneSteps = data.steps.filter((s) => s.status === 'DONE').length;
  const totalSteps = data.steps.length;
  const runningCount = data.steps.filter((s) => s.status === 'RUNNING').length;

  const graphLimitation = meta.limitations.find((l) => l.toLowerCase().startsWith('graphify:'));
  const { stages: mapped } = mapStepsToStages(data.steps, {
    submitted: true,
    investigationStatus: data.status,
    reportReady: meta.ready,
    hypothesesCount: meta.hypotheses,
    testRunsCount: meta.testRuns,
    testRunnerError: meta.testRunnerError,
    graphifyState: graphLimitation ? 'failed' : graphify,
    graphifyError: graphifyError ?? graphLimitation ?? null,
  });

  // Build the full 9-stage workflow from backend steps + report state only.
  const displayStages: DisplayStage[] = [];
  const rename = (stage: StageState): DisplayStage => ({
    ...stage,
    label: STAGE_TITLES[stage.id] ?? stage.label,
  });
  for (const stage of mapped) {
    displayStages.push(rename(stage));
    if (stage.id === 'retrieve') {
      const hasMatches = meta.ready && meta.history > 0;
      displayStages.push({
        id: 'duplicate',
        label: 'Duplicate Detection',
        status: hasMatches ? 'DONE' : 'PENDING',
        detail: meta.ready
          ? (hasMatches ? `${meta.history} historical matches recorded in the report.` : 'No duplicate candidates recorded in the report.')
          : 'Awaiting historical retrieval and report.',
      });
    }
  }
  const verificationValue = meta.verificationStatus ?? data.verification_status;
  displayStages.push({
    id: 'verification',
    label: 'Verification',
    status: verificationStageStatus(verificationValue),
    detail: verificationValue
      ? `Verification status: ${verificationValue.replace('_', ' ')}.`
      : 'Verification has not been recorded yet.',
  });
  displayStages.push({
    id: 'review',
    label: 'Human Review',
    status: reviewStageStatus(meta.reviewDecision),
    detail: meta.reviewDecision && meta.reviewDecision !== 'PENDING'
      ? `Review decision: ${meta.reviewDecision.replace('_', ' ')}.`
      : 'Human review is mandatory before any Draft PR is created.',
  });

  const selectedStage = displayStages.find((s) => s.id === selected) ?? null;

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Workspace / Investigations"
        title={reportTitle || `Investigation ${data.id.slice(0, 8)}`}
        actions={
          <>
            <span className="inline-flex max-w-[180px] items-center gap-1.5 border border-border-subtle bg-white px-2 py-1 font-mono text-[11px] text-ink-muted" title={data.id}>
              <span className="truncate">{data.id.slice(0, 8)}</span>
              <button type="button" onClick={() => copyToClipboard(data.id)} aria-label="Copy investigation ID" title="Copy ID" className="shrink-0 hover:text-ink">
                <Copy className="h-3 w-3" aria-hidden />
              </button>
            </span>
            <Button variant="secondary" size="sm" onClick={refresh} title="Refresh status">
              <RefreshCw className="h-3.5 w-3.5" aria-hidden /> Refresh
            </Button>
            {meta.ready && (
              <Button variant="primary" size="sm" asChild>
                <Link to={`/investigations/${data.id}/report`}>
                  <FileBarChart2 className="h-3.5 w-3.5" aria-hidden /> View Report
                </Link>
              </Button>
            )}
          </>
        }
      />

      <Card className="mt-5">
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-5">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={data.status} dot />
            {data.verification_status && <StatusBadge status={data.verification_status} />}
            {!isTerminal && (
              <span className="font-mono text-xs text-ink-muted">{formatElapsed(data.created_at)}</span>
            )}
          </div>
          <div className="flex items-center gap-3 font-mono text-xs text-ink-muted">
            <span>{doneSteps} / {totalSteps} backend steps complete</span>
            {runningCount > 0 && <StatusBadge status="RUNNING" dot />}
          </div>
        </div>
        {totalSteps > 0 && (
          <div
            role="progressbar"
            aria-label="Completed backend steps"
            aria-valuenow={doneSteps}
            aria-valuemin={0}
            aria-valuemax={totalSteps}
            className="h-1.5 w-full bg-bg-elevated"
          >
            <div
              className={cn('h-full transition-[width] duration-300', data.status === 'FAILED' ? 'bg-accent-red' : data.status === 'COMPLETED' ? 'bg-accent-green' : 'bg-accent-yellow')}
              style={{ width: `${(doneSteps / totalSteps) * 100}%` }}
            />
          </div>
        )}
      </Card>

      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-12">
        <section className="lg:col-span-4" aria-label="Investigation pipeline">
          <h2 className="bl-label mb-2">Workflow · 9 Stages</h2>
          <StageProcessView
            stages={displayStages}
            selected={selected}
            onSelect={(stageId) => setSelected((cur) => (cur === stageId ? null : stageId))}
          />
        </section>
        <section className="min-w-0 lg:col-span-8" aria-label="Stage inspection">
          <h2 className="bl-label mb-2">Stage Evidence</h2>
          {selectedStage ? (
            <StageInspector
              stage={selectedStage}
              meta={meta}
              timeline={buildStepTimeline(data.steps)}
              investigationId={data.id}
              onClose={() => setSelected(null)}
            />
          ) : (
            <EmptyState
              icon="view_in_ar"
              title="Select a stage to inspect its evidence"
              body="Each stage shows real backend step timings, produced summaries, and recorded errors — never simulated progress."
            />
          )}
        </section>
      </div>

      {isTerminal && (
        <Card className={cn('mt-5', data.status === 'COMPLETED' || data.status === 'NEEDS_REVIEW' ? 'border-l-4 border-l-accent-green' : 'border-l-4 border-l-accent-red')}>
          <div className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-5">
            <div className="min-w-0">
              <p className="font-headline text-sm font-bold text-ink">
                {data.status === 'FAILED' ? 'Investigation failed' : 'Investigation finished'}
              </p>
              <p className="mt-0.5 text-xs text-ink-muted">
                {meta.ready
                  ? 'Full evidence report is available for review.'
                  : data.status === 'FAILED'
                    ? 'The investigation failed. No completed report is available.'
                    : 'Waiting for the evidence report to become ready.'}
              </p>
            </div>
            {meta.ready && (
              <Button variant="dark" size="md" asChild>
                <Link to={`/investigations/${data.id}/report`}>
                  <FileBarChart2 className="h-4 w-4" aria-hidden /> View Report
                </Link>
              </Button>
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
