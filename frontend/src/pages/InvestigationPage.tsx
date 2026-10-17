import { useParams, Link } from 'react-router-dom';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, Copy, RefreshCw, FileBarChart2, AlertTriangle, Pause } from 'lucide-react';
import { useInvestigation } from '@/hooks/useInvestigation';
import { StatusPill } from '@/components/light/StatusPill';
import { ErrorPanel, LoadingPanel } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { StageProcessView } from '@/components/process/StageProcessView';
import { cn } from '@/lib/utils';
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
  type StageId,
  type StageState,
} from '@/services/stageMapping';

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
  if (Number.isNaN(ms)) return null;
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
};

/** Stitch inspector (code.html:381-447): real step data only. No log stream — the backend exposes none. */
function StageInspector({
  stage,
  meta,
  timeline,
  investigationId,
  onClose,
}: {
  stage: StageState;
  meta: ReportMeta;
  timeline: ReturnType<typeof buildStepTimeline>;
  investigationId: string;
  onClose: () => void;
}) {
  const src = stage.sourceStep;
  const duration = formatDuration(src?.started_at ?? null, src?.finished_at ?? null);

  let evidence: string;
  if (stage.id === 'submit') {
    evidence = 'Created via POST /investigations (201).';
  } else if (stage.id === 'graph') {
    if (meta.graphFiles !== null) {
      evidence = `${meta.graphFiles} files · ${meta.graphSymbols} symbols · ${meta.graphEdges} edges (graphify meta).`;
    } else {
      evidence = stage.status === 'DONE' ? 'Graphify artifact available.' : (stage.detail ?? 'Graph generation pending.');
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
    evidence = stage.detail ?? 'No details available yet.';
  }

  return (
    <div role="dialog" aria-label={`${stage.label} details`} className="flex flex-col gap-4 border-2 border-black bg-white p-5 shadow-brutal">
      <div className="flex flex-col gap-2 border-b-2 border-black pb-3">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[11px] font-bold uppercase tracking-widest text-[#555]">Inspection node</span>
          <StatusPill status={stage.status} />
        </div>
        <h2 className="font-headline text-lg font-bold text-black">{stage.label}</h2>
        <p className="font-body text-xs text-[#4a4a4a]">
          {stage.detail ?? 'No additional details reported by the backend for this stage.'}
        </p>
      </div>

      <div className="flex flex-col gap-2 border-2 border-black bg-[#f5f0e8] p-3 font-mono text-xs shadow-brutal-sm">
        <div className="flex items-center justify-between">
          <span className="text-[#555]">Started</span>
          <span className="font-bold text-black">{src?.started_at ? formatDateTime(src.started_at) : '—'}</span>
        </div>
        <div className="flex items-center justify-between border-t border-black/10 pt-1.5">
          <span className="text-[#555]">Finished</span>
          <span className={cn('font-bold', src?.finished_at ? 'text-black' : 'text-[#e63b2e]')}>
            {src?.finished_at ? formatDateTime(src.finished_at) : 'In progress…'}
          </span>
        </div>
        <div className="flex items-center justify-between border-t border-black/10 pt-1.5">
          <span className="text-[#555]">Duration</span>
          <span className="font-bold text-black">{duration ?? '—'}</span>
        </div>
        <div className="flex items-center justify-between border-t border-black/10 pt-1.5">
          <span className="text-[#555]">Evidence</span>
          <span className="font-bold text-[#0055ff]">{evidence}</span>
        </div>
        <div className="flex items-center justify-between border-t border-black/10 pt-1.5">
          <span className="text-[#555]">Evidence total</span>
          <span className="font-bold text-[#0055ff]">
            {meta.hypotheses + meta.locations + meta.testRuns + meta.history}
          </span>
        </div>
      </div>

      {timeline.length > 0 && (
        <div className="border-2 border-black bg-white p-3 shadow-brutal-sm">
          <h3 className="mb-2 font-headline text-xs font-bold uppercase tracking-wider text-black">Step timeline</h3>
          <ul className="space-y-1 font-mono text-[11px] text-[#555]">
            {timeline.map((e, i) => (
              <li key={`${e.at}-${i}`} className="flex gap-2">
                <span className="shrink-0 text-black">{new Date(e.at).toLocaleTimeString()}</span>
                <span className={e.kind === 'error' ? 'text-[#e63b2e]' : ''}>{e.label}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {src?.error && (
        <p className="border-2 border-black bg-[#ffdad6] p-2 font-mono text-xs font-bold text-black">{src.error}</p>
      )}

      {stage.id === 'graph' && stage.status === 'DONE' && (
        <Link to={`/investigations/${investigationId}/report#repository-graph`} className="font-mono text-[11px] font-bold text-[#0055ff] underline hover:text-[#e63b2e]">
          Open repository graph in report →
        </Link>
      )}

      <div className="border-t-2 border-black pt-3">
        <LButton variant="white" onClick={onClose}>Close</LButton>
      </div>
    </div>
  );
}

export function InvestigationPage() {
  const { id } = useParams<{ id: string }>();
  const investigationId = id ?? '';
  const { data, error, loading, refresh, stalled } = useInvestigation(investigationId);
  const [reportTitle, setReportTitle] = useState('');
  const [selected, setSelected] = useState<StageId | null>(null);
  const [meta, setMeta] = useState<ReportMeta>(INITIAL_META);
  const [graphify, setGraphify] = useState<GraphifyState>('pending');
  const [graphifyError, setGraphifyError] = useState<string | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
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
    // Only fetch the report once the run is terminal: while PENDING/RUNNING
    // the endpoint correctly answers 409, which just spams the console.
    if (!investigationId || !statusKey || !isTerminal) return;
    let cancelled = false;
    getReport(investigationId)
      .then((report) => {
        if (cancelled || !mountedRef.current) return;
        const runnerError = report.test_runs.find((r) => r.error)?.error ?? null;
        setMeta({
          ready: true,
          hypotheses: report.hypotheses.length,
          testRuns: report.test_runs.length,
          testRunnerError: runnerError,
          limitations: report.limitations,
          locations: report.code_locations.length,
          history: report.history_matches.length,
          graphFiles: meta.graphFiles,
          graphSymbols: meta.graphSymbols,
          graphEdges: meta.graphEdges,
        });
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
    return () => {
      cancelled = true;
    };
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
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 150_000);
    probeGraphify(getGraphifyUrl(investigationId), 150_000)
      .then((res) => {
        if (!mountedRef.current) return;
        const ct = res.headers.get('content-type') ?? '';
        if (res.ok && ct.includes('text/html')) {
          setGraphify('ready');
        } else if (!res.ok) {
          setGraphify('failed');
          setGraphifyError(`Graphify unavailable (HTTP ${res.status}).`);
        }
      })
      .catch(() => {
        if (!mountedRef.current) return;
        setGraphify((g) => (g === 'ready' ? g : 'pending'));
      })
      .finally(() => clearTimeout(timer));
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [investigationId]);

  if (loading && !data) {
    return (
      <div className="mx-auto w-full max-w-5xl flex-1 p-8">
        <LoadingPanel message="Loading investigation..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto w-full max-w-2xl flex-1 p-8">
        <Link to="/investigations" className="mb-4 flex items-center gap-1.5 font-mono text-xs text-[#555] hover:text-black">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to investigations
        </Link>
        <ErrorPanel code={error.code} message={error.message} onRetry={refresh} />
        {error.status === 404 && (
          <p className="mt-3 text-center font-body text-sm text-[#555]">
            Investigation not found. Check the ID and try again.
          </p>
        )}
      </div>
    );
  }

  if (!data) return null;

  const doneSteps = data.steps.filter((s) => s.status === 'DONE').length;
  const totalSteps = data.steps.length;
  const progress = totalSteps > 0 ? (doneSteps / totalSteps) * 100 : 0;
  const runningCount = data.steps.filter((s) => s.status === 'RUNNING').length;

  const graphLimitation = meta.limitations.find((l) => l.toLowerCase().startsWith('graphify:'));
  const { stages, extras } = mapStepsToStages(data.steps, {
    submitted: true,
    investigationStatus: data.status,
    reportReady: meta.ready,
    hypothesesCount: meta.hypotheses,
    testRunsCount: meta.testRuns,
    testRunnerError: meta.testRunnerError,
    graphifyState: graphLimitation ? 'failed' : graphify,
    graphifyError: graphifyError ?? graphLimitation ?? null,
  });
  const selectedStage = stages.find((s) => s.id === selected) ?? null;
  const selectedIndex = stages.findIndex((s) => s.id === selected);

  return (
    <div className="mx-auto w-full max-w-6xl flex-1 p-6 md:p-8">
      {/* Header: breadcrumbs + status + timer + actions (Stitch code.html:169-204) */}
      <div className="flex flex-col gap-4 border-2 border-black bg-white p-4 shadow-brutal md:flex-row md:items-center md:justify-between">
        <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
          <Link to="/investigations" className="font-bold text-black hover:underline">investigations</Link>
          <span className="font-bold text-[#d0cbc3]">/</span>
          <span className="max-w-xs truncate border border-black bg-[#f5f0e8] px-2 py-0.5 font-bold text-black" title={data.id}>
            {reportTitle || data.id.slice(0, 8)}
          </span>
          <button onClick={() => copyToClipboard(data.id)} className="text-[#555] hover:text-black" title="Copy ID">
            <Copy className="h-3 w-3" />
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <StatusPill status={data.status} />
          {data.verification_status && <StatusPill status={data.verification_status} />}
          {!isTerminal && (
            <span className="flex items-center gap-1 font-mono text-xs text-[#555]">
              <MaterialIcon name="schedule" className="text-[15px]" />
              {formatElapsed(data.created_at)}
            </span>
          )}
          <LButton variant="white" onClick={refresh} title="Refresh" aria-label="Refresh">
            <RefreshCw className="h-3.5 w-3.5" />
          </LButton>
          <button
            type="button"
            disabled
            title="Pause is not available in this demo build"
            className="flex cursor-not-allowed items-center gap-1.5 border-2 border-black bg-white px-3 py-1.5 font-headline text-xs font-bold text-black opacity-60"
          >
            <Pause className="h-3.5 w-3.5" /> Pause
          </button>
          <Link
            to={`/investigations/${data.id}/report`}
            className="flex items-center gap-1 border-2 border-black bg-[#e63b2e] px-3.5 py-1.5 font-headline text-xs font-bold text-white shadow-brutal-sm transition-all hover:translate-x-[1px] hover:translate-y-[1px] active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
          >
            View Report <MaterialIcon name="arrow_forward" className="text-[16px]" />
          </Link>
        </div>
      </div>

      {/* Stalled banner */}
      {stalled && !isTerminal && (
        <div className="mt-4 flex items-start gap-2 border-2 border-black bg-white px-3 py-2.5 text-[11px] text-black shadow-brutal-sm" role="status">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#e63b2e]" />
          <span>
            Investigation has not progressed in 60s — the backend may still be working.{' '}
            <button type="button" onClick={refresh} className="font-bold underline">
              Refresh to keep watching.
            </button>
          </span>
        </div>
      )}

      {/* Progress */}
      {totalSteps > 0 && (
        <div className="mt-4 space-y-2 border-2 border-black bg-white p-4 shadow-brutal">
          <div className="flex items-center justify-between font-mono text-xs">
            <span className="font-bold uppercase tracking-wider text-black">
              Investigation Progress{!isTerminal && runningCount > 0 && ` (step ${doneSteps + 1}/${totalSteps})`}
            </span>
            <span className="text-[#555]">{doneSteps} / {totalSteps} steps</span>
          </div>
          <div className="h-2.5 overflow-hidden border-2 border-black bg-[#f5f0e8]">
            <div
              className={cn(
                'h-full border-r-2 border-black transition-all duration-700',
                data.status === 'FAILED' ? 'bg-[#e63b2e]' : data.status === 'COMPLETED' ? 'bg-[#10b981]' : 'bg-[#ffcc00]'
              )}
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Canvas + inspector */}
      <div className="mt-4 space-y-4">
        <h2 className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#555]">Pipeline</h2>
        <StageProcessView
          stages={stages}
          selected={selected}
          onSelect={(stageId) => setSelected((cur) => (cur === stageId ? null : stageId))}
        />
        {selectedStage && (
          <StageInspector
            stage={selectedStage}
            meta={meta}
            timeline={buildStepTimeline(data.steps)}
            investigationId={data.id}
            onClose={() => setSelected(null)}
          />
        )}
        {selectedIndex >= 0 && (
          <p className="font-mono text-[11px] text-[#555]">
            Inspecting stage {selectedIndex + 1} of {stages.length}
          </p>
        )}
        {extras.length > 0 && (
          <div className="border-2 border-black bg-white p-3 shadow-brutal-sm">
            <h3 className="mb-2 font-headline text-xs font-bold uppercase tracking-wider text-black">
              Additional backend steps
            </h3>
            <ul className="space-y-1">
              {extras.map((s) => (
                <li key={s.name} className="flex items-center gap-2 font-mono text-xs text-[#555]">
                  <span className="border border-black bg-[#f5f0e8] px-1.5 py-0.5 font-bold text-black">{s.status}</span>
                  <span className="truncate">{s.name}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Report link */}
      {isTerminal && (
        <div className={cn(
          'mt-4 flex items-center justify-between gap-4 border-2 border-black p-4 shadow-brutal',
          data.status === 'COMPLETED' || data.status === 'NEEDS_REVIEW' ? 'bg-[#ffcc00]' : 'bg-white'
        )}>
          <div>
            <p className="font-headline text-sm font-bold text-black">Investigation complete</p>
            <p className="mt-0.5 font-body text-xs text-[#4a4a4a]">
              {data.status === 'FAILED'
                ? 'The investigation failed. Some evidence may still be available.'
                : 'View the full evidence report with hypotheses, code locations, and test results.'}
            </p>
          </div>
          <Link
            to={`/investigations/${data.id}/report`}
            className="flex shrink-0 items-center gap-2 border-2 border-black bg-black px-4 py-2 font-headline text-sm font-bold text-white shadow-brutal transition-all hover:translate-x-[1px] hover:translate-y-[1px] active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
          >
            <FileBarChart2 className="h-4 w-4" />
            View Report
          </Link>
        </div>
      )}
    </div>
  );
}
