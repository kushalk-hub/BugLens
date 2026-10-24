import { useEffect, useRef, useState, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Copy,
  CheckCheck,
  FileCode2,
  BookOpen,
  FlaskConical,
  AlertTriangle,
  HelpCircle,
  Lightbulb,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { getReport, getGraphifyUrl, getGraphifyMeta, proposePatch, verifyCandidate, createDraftPR } from '@/services/investigations';
import { aggregateTestOutcome } from '@/services/reportAggregation';
import { ApiError } from '@/services/apiClient';
import { StatusPill } from '@/components/light/StatusPill';
import { ErrorPanel } from '@/components/light/Panels';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { GraphView } from '@/components/GraphView';
import type { ReportResponse, Hypothesis, CodeLocation, TestRun, GraphifyMetaResponse, VerificationResponse } from '@/types';
import { cn } from '@/lib/utils';

const hypothesisStatusColors: Record<string, string> = {
  PROPOSED: 'bg-[#ffcc00] text-black border-black',
  SUPPORTED: 'bg-[#10b981] text-white border-black',
  CONTRADICTED: 'bg-[#e63b2e] text-white border-black',
  UNKNOWN: 'bg-[#f2ede5] text-black border-black',
};

function SectionHeader({ icon, title, count }: { icon: React.ReactNode; title: string; count?: number }) {
  return (
    <div className="mb-3 flex items-center gap-2">
      <span className="text-black">{icon}</span>
      <h2 className="font-headline text-lg font-bold text-black">{title}</h2>
      {count !== undefined && (
        <span className="border-2 border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold shadow-brutal-sm">
          {count}
        </span>
      )}
    </div>
  );
}

function HypothesisItem({ h }: { h: Hypothesis }) {
  return (
    <div className={cn('shadow-brutal-sm flex flex-col gap-2 border-2 border-black bg-white p-3.5', hypothesisStatusColors[h.status] ?? hypothesisStatusColors.UNKNOWN)}>
      <div className="flex items-start justify-between gap-2">
        <p className="flex-1 font-body text-sm text-black">{h.statement}</p>
        <span className="shrink-0 border-2 border-black px-2 py-0.5 font-mono text-[10px] font-bold uppercase">
          {h.status}
        </span>
      </div>
      {h.confidence !== null && (
        <div className="flex items-center gap-2">
          <span className="font-mono text-[10px] text-[#555]">Confidence</span>
          <div className="h-2.5 flex-1 overflow-hidden border-2 border-black bg-white">
            <div className="h-full bg-black" style={{ width: `${h.confidence * 100}%` }} />
          </div>
          <span className="font-mono text-[10px] font-bold">{Math.round(h.confidence * 100)}%</span>
        </div>
      )}
    </div>
  );
}

export const CodeLocationItem = ({ loc }: { loc: CodeLocation }) => (
  <div className="flex flex-col gap-1.5 border-2 border-black bg-white p-3 shadow-brutal-sm">
    <div className="flex flex-wrap items-center gap-2">
      <span className="border-2 border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold text-black">
        {loc.file_path}
        {loc.start_line && `:${loc.start_line}`}
        {loc.end_line && loc.end_line !== loc.start_line ? `–${loc.end_line}` : ''}
      </span>
      {loc.symbol && <span className="font-mono text-xs font-bold text-[#0055ff]">{loc.symbol}</span>}
    </div>
    <p className="font-body text-xs text-black">{loc.reason}</p>
  </div>
);

function TestRunItem({ run }: { run: TestRun }) {
  const defaultOpen = run.outcome === 'FAILED' || run.outcome === 'INCONCLUSIVE';
  const [showLogs, setShowLogs] = useState(defaultOpen);
  const truncate = (value: string) => {
    const lines = value.split('\n');
    if (lines.length <= 400) return { text: value, truncated: 0 };
    return { text: lines.slice(0, 400).join('\n'), truncated: lines.length - 400 };
  };
  const out = run.stdout ? truncate(run.stdout) : null;
  const err = run.stderr ? truncate(run.stderr) : null;
  return (
    <div className="overflow-hidden border-2 border-black bg-white shadow-brutal">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b-2 border-black px-4 py-3">
        <div className="flex flex-wrap items-center gap-2 min-w-0">
          <StatusPill status={run.outcome} />
          <span className="truncate font-mono text-xs text-black">$ {run.command}</span>
        </div>
        <div className="flex shrink-0 items-center gap-3 font-mono text-xs text-[#555]">
          {run.duration_ms !== null && <span>{run.duration_ms}ms</span>}
          {run.exit_code !== null && <span>exit:{run.exit_code}</span>}
          {(run.stdout || run.stderr || run.error) && (
            <button onClick={() => setShowLogs(!showLogs)} className="font-mono text-xs font-bold uppercase text-[#555] hover:text-black">
              {showLogs ? 'Hide' : 'Show'} terminal
            </button>
          )}
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 px-4 py-3 text-xs font-mono">
        <div className="text-center">
          <div className="text-lg font-bold text-black">{run.passed ?? '—'}</div>
          <div className="text-[10px] uppercase text-[#555]">Passed</div>
        </div>
        <div className="text-center">
          <div className="text-lg font-bold text-[#e63b2e]">{run.failed ?? '—'}</div>
          <div className="text-[10px] uppercase text-[#555]">Failed</div>
        </div>
        <div className="text-center">
          <div className="text-lg font-bold text-[#555]">{run.skipped ?? '—'}</div>
          <div className="text-[10px] uppercase text-[#555]">Skipped</div>
        </div>
      </div>
      {showLogs && (run.stdout || run.stderr || run.error) && (
        <div className="border-t-2 border-black bg-[#0f172a] px-4 py-3 font-mono text-xs text-[#e2e8f0]">
          <div className="mb-1 text-[10px] uppercase tracking-wider text-[#94a3b8]">terminal output</div>
          {run.error && <p className="mb-2 font-bold text-[#f87171]">{run.error}</p>}
          {out && (
            <div>
              <div className="text-[10px] uppercase text-[#64748b]">stdout</div>
              <pre className="max-h-96 overflow-y-auto whitespace-pre-wrap">{out.text}</pre>
              {out.truncated > 0 && <div className="mt-1 text-[#fca5a5]">…{out.truncated} lines truncated</div>}
            </div>
          )}
          {err && (
            <div className="mt-2">
              <div className="text-[10px] uppercase text-[#64748b]">stderr</div>
              <pre className="max-h-96 overflow-y-auto whitespace-pre-wrap text-[#fca5a5]">{err.text}</pre>
              {err.truncated > 0 && <div className="mt-1 text-[#fca5a5]">…{err.truncated} lines truncated</div>}
            </div>
          )}
          {!run.stdout && !run.stderr && !run.error && (
            <p className="italic text-[#94a3b8]">No output captured for this run.</p>
          )}
        </div>
      )}
      {!run.stdout && !run.stderr && !run.error && (
        <div className="border-t-2 border-black px-4 py-2 font-mono text-xs italic text-[#555]">
          No output captured for this run.
        </div>
      )}
    </div>
  );
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const [failed, setFailed] = useState(false);
  const handleCopy = () => {
    setFailed(false);
    if (!navigator.clipboard?.writeText) {
      setFailed(true);
      return;
    }
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }).catch(() => setFailed(true));
  };
  return (
    <span className="flex flex-col items-end gap-1">
      <button
        onClick={handleCopy}
        className="flex items-center gap-1.5 border-2 border-black bg-white px-3 py-1.5 font-headline text-xs font-bold uppercase shadow-brutal-sm transition-all active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
      >
        {copied ? <CheckCheck className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
        {copied ? 'Copied!' : 'Copy report'}
      </button>
      {failed && <span className="font-mono text-[10px] text-[#555]">Copy unavailable in this browser.</span>}
    </span>
  );
}

export function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const investigationId = id ?? '';
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [retryCount, setRetryCount] = useState(0);
  const [topologyFull, setTopologyFull] = useState(false);
  const [graphifyMeta, setGraphifyMeta] = useState<GraphifyMetaResponse | null>(null);
  const [patchBusy, setPatchBusy] = useState(false);
  const [verificationBusy, setVerificationBusy] = useState(false);
  const [draftPrBusy, setDraftPrBusy] = useState(false);
  const [draftPrUrl, setDraftPrUrl] = useState('');
  const [agentRuntime, setAgentRuntime] = useState('');
  const [verification, setVerification] = useState<VerificationResponse | null>(null);
  const [actionError, setActionError] = useState('');
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!topologyFull) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setTopologyFull(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [topologyFull]);

  const fetchReport = useCallback(() => {
    setLoading(true);
    setError(null);
    getReport(investigationId)
      .then((r) => {
        setReport(r);
        getGraphifyMeta(r.investigation_id)
          .then(setGraphifyMeta)
          .catch(() => setGraphifyMeta(null));
      })
      .catch((err: ApiError) => setError(err))
      .finally(() => setLoading(false));
  }, [investigationId]);

  useEffect(() => {
    if (investigationId) fetchReport();
    else {
      setLoading(false);
      setError(new ApiError('VALIDATION_ERROR', 'Missing investigation ID.', 400, [
        { field: 'id', issue: 'No investigation ID in the URL.' },
      ]));
    }
  }, [fetchReport, investigationId]);

  useEffect(() => {
    if (retryTimer.current) {
      clearTimeout(retryTimer.current);
      retryTimer.current = null;
    }
    if (error && error.status === 409 && retryCount < 40) {
      retryTimer.current = setTimeout(() => {
        setRetryCount((c) => c + 1);
        fetchReport();
      }, 1500);
    }
    return () => {
      if (retryTimer.current) {
        clearTimeout(retryTimer.current);
        retryTimer.current = null;
      }
    };
  }, [error, fetchReport, error?.status, retryCount]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center gap-4 py-20">
        <span aria-hidden className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-black border-t-transparent" />
        <p className="font-body text-sm text-[#555]">Loading investigation report...</p>
      </div>
    );
  }

  if (error) {
    const isNotReady = error.status === 409;
    const isUnknown = error.status === 404;
    return (
      <div className="mx-auto w-full max-w-3xl flex-1 p-5 md:p-7">
        <Link to={`/investigations/${investigationId}`} className="mb-4 flex items-center gap-1.5 font-mono text-xs text-[#555] hover:text-black">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to investigation
        </Link>
        <ErrorPanel code={error.code} message={error.message} onRetry={fetchReport} />
        {isNotReady && (
          <p className="mt-3 text-center font-body text-sm text-[#555]" role="status">
            Report not ready — investigation still running. Retrying automatically…
          </p>
        )}
        {isUnknown && (
          <p className="mt-3 text-center font-body text-sm text-[#555]">
            Unknown investigation. Check the ID and try again.
          </p>
        )}
      </div>
    );
  }

  if (!report) return null;

  const currentInvestigationId = report.investigation_id;
  const graphifySrc = getGraphifyUrl(report.investigation_id);

  async function generateCandidatePatch() {
    setPatchBusy(true);
    setActionError('');
    setVerification(null);
    try {
      const result = await proposePatch(currentInvestigationId, 'llm');
      setAgentRuntime(result.agent_runtime);
      if (!result.diff.trim()) {
        setActionError('The agent returned no patch. Review the localized evidence and try again.');
      }
      await fetchReport();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Patch generation failed.');
    } finally {
      setPatchBusy(false);
    }
  }

  async function verifyCandidatePatch() {
    setVerificationBusy(true);
    setActionError('');
    try {
      const result = await verifyCandidate(currentInvestigationId);
      setVerification(result);
      await fetchReport();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Candidate verification failed.');
    } finally {
      setVerificationBusy(false);
    }
  }

  async function submitDraftPR() {
    setDraftPrBusy(true);
    setActionError('');
    setDraftPrUrl('');
    try {
      const result = await createDraftPR(currentInvestigationId);
      setDraftPrUrl(result.pr_url);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Draft PR creation failed.');
    } finally {
      setDraftPrBusy(false);
    }
  }

  const reportText = `BugLens Investigation Report
Investigation ID: ${report.investigation_id}
Generated: ${report.generated_at}

BUG: ${report.bug.title}
${report.bug.description}

VERIFICATION: ${report.verification_status}
TEST OUTCOME: ${report.test_outcome}
REVIEW: ${report.review_decision}

FACTS:
${report.facts.map((f) => `- ${f}`).join('\n')}

HYPOTHESES:
${report.hypotheses.map((h) => `- [${h.status}] ${h.statement}`).join('\n')}

UNKNOWNS:
${report.unknowns.map((u) => `- ${u}`).join('\n')}

LIMITATIONS:
${report.limitations.map((l) => `- ${l}`).join('\n')}

Policy: ${report.policy_version}`;

  return (
    <div className="mx-auto w-full max-w-[1600px] flex-1 p-5 md:p-7">
      {/* Breadcrumb */}
      <Link to={`/investigations/${report.investigation_id}`} className="mb-4 flex items-center gap-1.5 font-mono text-xs text-[#555] hover:text-black">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to investigation
      </Link>

      {/* Hero card (Stitch evidence report) */}
      <section className="mb-6 flex flex-col gap-4 border-2 border-black bg-white p-6 shadow-brutal-lg">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {report.bug.severity && (
              <span className="border-2 border-black bg-[#ffdad6] px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-black">
                severity {report.bug.severity}
              </span>
            )}
            {report.bug.affected_service && (
              <span className="border-2 border-black bg-[#eaf0ff] px-2 py-0.5 font-mono text-[10px] font-bold text-black">
                service {report.bug.affected_service}
              </span>
            )}
            {report.bug.environment && (
              <span className="border-2 border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-[10px] font-bold text-black">
                env {report.bug.environment}
              </span>
            )}
            <button
              type="button"
              onClick={() => navigator.clipboard?.writeText(report.commit_sha ?? '')}
              className="flex items-center gap-1.5 border-2 border-black bg-[#f5f0e8] px-2.5 py-0.5 font-mono text-xs font-bold text-black shadow-brutal-sm transition-all hover:underline active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
              title="Click to copy commit hash"
            >
              <span className="text-[#555] font-medium">commit:</span>
              <span className="font-bold text-black underline decoration-2">{report.commit_sha ?? '—'}</span>
              <Copy className="h-3 w-3 text-[#555]" />
            </button>
          </div>
          <div className="flex items-center gap-2 font-mono text-xs font-bold text-black">
            <span className="h-2.5 w-2.5 rounded-full border border-black bg-[#10b981]" />
            <span>REPORT GENERATED {new Date(report.generated_at).toLocaleString()}</span>
            <span className="border border-black bg-[#f5f0e8] px-2 py-0.5">
              {aggregateTestOutcome(report.test_runs.map((r) => r.outcome))}
            </span>
          </div>
        </div>
        <div>
          <h1 className="font-headline text-2xl font-bold tracking-tight text-black md:text-3xl">
            {report.bug.title}
          </h1>
          <p className="mt-2 max-w-5xl font-body text-base leading-relaxed text-[#4a4a4a]">{report.bug.description}</p>
          {(report.bug.expected_behavior || report.bug.actual_behavior || report.bug.repro_steps) && (
            <div className="mt-3 grid gap-2 md:grid-cols-2">
              {report.bug.expected_behavior && (
                <div className="border-2 border-black bg-[#d1fae5] p-2.5">
                  <p className="font-mono text-[10px] font-bold uppercase text-black">Expected</p>
                  <p className="mt-1 font-body text-xs text-[#333]">{report.bug.expected_behavior}</p>
                </div>
              )}
              {report.bug.actual_behavior && (
                <div className="border-2 border-black bg-[#ffdad6] p-2.5">
                  <p className="font-mono text-[10px] font-bold uppercase text-black">Actual</p>
                  <p className="mt-1 font-body text-xs text-[#333]">{report.bug.actual_behavior}</p>
                </div>
              )}
              {report.bug.repro_steps && (
                <div className="border-2 border-black bg-white p-2.5 md:col-span-2">
                  <p className="font-mono text-[10px] font-bold uppercase text-black">Reproduction</p>
                  <pre className="mt-1 whitespace-pre-wrap font-mono text-[11px] text-[#333]">{report.bug.repro_steps}</pre>
                </div>
              )}
            </div>
          )}
          {(report.bug.time_range_start || report.bug.time_range_end) && (
            <p className="mt-2 font-mono text-[10px] text-[#555]">
              runtime window {report.bug.time_range_start ? new Date(report.bug.time_range_start).toLocaleString() : '—'} → {report.bug.time_range_end ? new Date(report.bug.time_range_end).toLocaleString() : '—'}
            </p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2.5 border-t-2 border-black/10 pt-3">
          <div className="flex items-center gap-1.5 border-2 border-black bg-[#d1fae5] px-3 py-1 shadow-brutal-sm font-headline text-xs font-bold text-black">
            <MaterialIcon name="check_circle" className="text-[16px] text-[#10b981]" />
            {report.verification_status}
          </div>
          <StatusPill status={report.test_outcome} />
          <StatusPill status={report.review_decision} />
        </div>
      </section>

      {report.context_pack && (
        <section className="border-2 border-black bg-[#eaf0ff] p-4 shadow-brutal-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="font-mono text-[10px] font-bold uppercase tracking-wider text-[#0055ff]">Evidence context · {report.context_pack.schema_version}</p>
              <p className="mt-1 font-body text-xs text-[#333]">A bounded, persisted snapshot of the evidence available to this investigation.</p>
            </div>
            <Link to="/review-queue" className="border-2 border-black bg-[#ffcc00] px-3 py-1.5 font-mono text-[10px] font-bold text-black shadow-brutal-sm hover:bg-[#f5bd00]">Open human review queue</Link>
          </div>
          <div className="mt-3 grid gap-2 text-[11px] sm:grid-cols-3">
            <div className="border border-black bg-white p-2"><span className="font-mono font-bold">HISTORICAL</span><p className="mt-1 text-[#555]">{report.context_pack.historical_evidence.length} bounded matches with source provenance</p></div>
            <div className="border border-black bg-white p-2"><span className="font-mono font-bold">CODE</span><p className="mt-1 text-[#555]">{report.context_pack.code_context.locations.length} locations · graph {report.context_pack.code_context.graph_status.toLowerCase()}</p></div>
            <div className="border border-black bg-white p-2"><span className="font-mono font-bold">OBSERVABILITY / RISK</span><p className="mt-1 text-[#555]">Metrics {report.context_pack.observability.status.toLowerCase()} · risk signals {report.context_pack.risk_signals.length ? report.context_pack.risk_signals[0].status.toLowerCase() : 'not supplied'}</p></div>
          </div>
          {report.context_pack.unknowns.length > 0 && <p className="mt-3 border-l-2 border-[#0055ff] pl-2 font-body text-[11px] text-[#333]">Unknowns: {report.context_pack.unknowns.join(' · ')}</p>}
        </section>
      )}

      <section className="my-6 border-2 border-black bg-[#f5f0e8] p-5 shadow-brutal-lg">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b-2 border-black pb-3">
          <div>
            <div className="flex items-center gap-2"><Sparkles className="h-5 w-5" /><h2 className="font-headline text-lg font-bold text-black">Patch Agent</h2></div>
            <p className="mt-1 max-w-3xl font-body text-xs text-[#4a4a4a]">Generate a candidate diff from the pinned source context, then verify it against the baseline in a disposable checkout. The working repository is not modified.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => void generateCandidatePatch()} disabled={patchBusy || !report.code_locations.length} className="flex items-center gap-2 border-2 border-black bg-[#ffcc00] px-3 py-2 font-headline text-xs font-bold uppercase shadow-brutal-sm disabled:cursor-not-allowed disabled:opacity-50">
              {patchBusy ? 'Agent working…' : report.candidate_diff ? 'Regenerate patch' : 'Generate patch'}
            </button>
            <button type="button" onClick={() => void verifyCandidatePatch()} disabled={verificationBusy || !report.candidate_diff} className="flex items-center gap-2 border-2 border-black bg-black px-3 py-2 font-headline text-xs font-bold uppercase text-white shadow-brutal-sm disabled:cursor-not-allowed disabled:opacity-50">
              {verificationBusy ? 'Running checks…' : 'Verify candidate'}
            </button>
          </div>
        </div>
        {(report.candidate_agent_runtime || agentRuntime) && <p className="mt-3 font-mono text-[11px] text-[#333]">Patch provider: <strong>{report.candidate_agent_runtime || agentRuntime}</strong></p>}
        {actionError && <p role="alert" className="mt-3 border-2 border-black bg-[#ffdad6] p-3 font-mono text-xs text-black">{actionError}</p>}
        {report.candidate_diff ? (
          <pre className="mt-3 max-h-[480px] overflow-auto border-2 border-black bg-[#101820] p-4 font-mono text-xs leading-relaxed text-[#e2e8f0]">{report.candidate_diff}</pre>
        ) : <p className="mt-3 font-mono text-xs text-[#555]">No candidate patch has been generated yet.</p>}
        {verification && <div role="status" className="mt-3 grid gap-2 border-2 border-black bg-white p-3 font-mono text-xs sm:grid-cols-3">
          <div><span className="text-[#555]">Verdict</span><p className="font-bold text-black">{verification.verdict}</p></div>
          <div><span className="text-[#555]">Baseline</span><p className="font-bold text-black">{verification.baseline_run?.outcome ?? 'NOT RUN'} · {verification.baseline_run?.failed ?? 0} failed</p></div>
          <div><span className="text-[#555]">Candidate</span><p className="font-bold text-black">{verification.candidate_run?.outcome ?? 'NOT RUN'} · {verification.candidate_run?.passed ?? 0} passed</p></div>
          {verification.reasons.length > 0 && <p className="sm:col-span-3 border-t border-black/15 pt-2 text-[#333]">{verification.reasons.join(' · ')}</p>}
        </div>}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-black/20 pt-3">
          <div className="font-mono text-[10px] text-[#555]">
            {report.review_decision === 'APPROVED' && report.verification_status === 'VERIFIED'
              ? 'Verified candidate and human approval recorded. This action opens a draft PR only.'
              : 'Draft PR requires a VERIFIED candidate and an APPROVED human review decision.'}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {report.review_decision !== 'APPROVED' && <Link to="/review-queue" className="border-2 border-black bg-white px-3 py-1.5 font-mono text-[10px] font-bold text-black shadow-brutal-sm hover:bg-[#ffcc00]">Review first</Link>}
            <button type="button" onClick={() => void submitDraftPR()} disabled={draftPrBusy || !report.candidate_diff || report.verification_status !== 'VERIFIED' || report.review_decision !== 'APPROVED'} className="border-2 border-black bg-[#10b981] px-3 py-1.5 font-mono text-[10px] font-bold text-black shadow-brutal-sm disabled:cursor-not-allowed disabled:opacity-50">
              {draftPrBusy ? 'Opening draft PR…' : 'Create GitHub draft PR'}
            </button>
          </div>
        </div>
        {draftPrUrl && <a className="mt-3 inline-flex items-center gap-1 font-mono text-xs font-bold text-[#0055ff] underline" href={draftPrUrl} target="_blank" rel="noreferrer">Open draft PR: {draftPrUrl}</a>}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-black/20 pt-3">
          <p className="font-mono text-[10px] text-[#555]">Patch generation and verification use a disposable checkout. GitHub submission creates a separate branch and draft PR only; BugLens never merges.</p>
          <Link to="/review-queue" className="border-2 border-black bg-white px-3 py-1.5 font-mono text-[10px] font-bold text-black shadow-brutal-sm hover:bg-[#ffcc00]">Open review queue</Link>
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Left column (7 cols) */}
        <div className="flex flex-col gap-6 xl:col-span-7">
          {/* Hypotheses */}
          <section className="flex flex-col gap-4 border-2 border-black bg-white p-5 shadow-brutal-lg">
            <div className="flex items-center justify-between border-b-2 border-black pb-3">
              <div className="flex items-center gap-2">
                <Lightbulb className="h-5 w-5 text-black" />
                <h2 className="font-headline text-lg font-bold text-black">Root-Cause Hypotheses</h2>
              </div>
              <span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold">
                {report.hypotheses.length} CANDIDATES PROBED
              </span>
            </div>
            {report.hypotheses.length === 0 ? (
              <p className="font-body text-sm italic text-[#555]">No hypotheses were generated.</p>
            ) : (
              <div className="flex flex-col gap-3">
                {report.hypotheses.map((h, i) => (
                  <HypothesisItem key={`${h.status}:${i}`} h={h} />
                ))}
              </div>
            )}
          </section>

          {/* Code locations table */}
          <section className="flex flex-col gap-4 border-2 border-black bg-white p-5 shadow-brutal-lg">
            <div className="flex items-center justify-between border-b-2 border-black pb-3">
              <div className="flex items-center gap-2">
                <FileCode2 className="h-5 w-5 text-black" />
                <h2 className="font-headline text-lg font-bold text-black">Flagged Source Locations</h2>
              </div>
              <span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold">
                {report.code_locations.length} FAULT LINES DETECTED
              </span>
            </div>
            <div className="overflow-x-auto border-2 border-black shadow-brutal-sm">
              <table className="w-full table-fixed border-collapse text-left font-mono text-xs">
                <thead className="bg-black text-white">
                  <tr>
                    <th className="w-[30%] border-r-2 border-black py-2.5 px-3">Path</th>
                    <th className="w-[20%] border-r-2 border-black py-2.5 px-3">Symbol</th>
                    <th className="w-[9%] border-r-2 border-black py-2.5 px-3">Lines</th>
                    <th className="w-[32%] border-r-2 border-black py-2.5 px-3">Reason</th>
                    <th className="w-[9%] py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y-2 divide-black bg-white">
                  {report.code_locations.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="p-4 text-center font-body text-xs italic text-[#555]">
                        No code locations identified for this investigation.
                      </td>
                    </tr>
                  ) : (
                    report.code_locations.map((loc, i) => (
                      <tr key={`${loc.file_path}:${i}`} className="align-top hover:bg-[#f5f0e8]">
                        <td className="border-r-2 border-black py-3 px-3 font-bold break-all text-black">{loc.file_path}</td>
                        <td className="border-r-2 border-black py-3 px-3 font-bold break-words text-[#0055ff]">{loc.symbol ?? '—'}</td>
                        <td className="border-r-2 border-black py-3 px-3 whitespace-nowrap text-[#4a4a4a]">
                          {loc.start_line && loc.end_line
                            ? `L${loc.start_line}–${loc.end_line}`
                            : loc.start_line
                            ? `L${loc.start_line}`
                            : '—'}
                        </td>
                        <td className="border-r-2 border-black py-3 px-3 whitespace-normal break-words font-body leading-relaxed text-[#4a4a4a]">{loc.reason}</td>
                        <td className="py-3 px-3 text-right">
                          <button
                            type="button"
                            disabled
                            title="Diff view is not available in this build"
                            className="cursor-not-allowed border-2 border-black bg-white px-2.5 py-1 font-headline text-[11px] font-bold opacity-60 shadow-brutal-sm"
                          >
                            View Diff (unavailable)
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>

          {/* Facts vs unknowns */}
          <section className="grid grid-cols-1 gap-5">
            <div className="flex flex-col gap-3 border-2 border-black bg-white p-5 shadow-brutal-lg">
              <div className="flex items-center gap-2 border-b-2 border-black pb-2">
                <ShieldAlert className="h-5 w-5 text-[#10b981]" />
                <h3 className="font-headline text-sm font-bold uppercase tracking-wide text-black">
                  Verified Facts ({report.facts.length})
                </h3>
              </div>
              <div className="flex flex-col gap-2.5 font-mono text-xs">
                {report.facts.length === 0 ? (
                  <div className="border border-black bg-[#f5f0e8] p-2.5">
                    <span className="text-[#555] italic">No confirmed facts.</span>
                  </div>
                ) : (
                  report.facts.map((f) => (
                    <div key={f.slice(0, 64)} className="flex items-start gap-2 border border-black bg-[#f5f0e8] p-2.5">
                      <CheckCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#10b981]" />
                      <span className="leading-snug text-black">{f}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
            <div className="flex flex-col gap-3 border-2 border-black bg-white p-5 shadow-brutal-lg">
              <div className="flex items-center gap-2 border-b-2 border-black pb-2">
                <HelpCircle className="h-5 w-5 text-[#ffcc00]" />
                <h3 className="font-headline text-sm font-bold uppercase tracking-wide text-black">
                  Remaining Unknowns ({report.unknowns.length})
                </h3>
              </div>
              <div className="flex flex-col gap-2.5 font-mono text-xs">
                {report.unknowns.length === 0 ? (
                  <div className="border border-black bg-[#f5f0e8] p-2.5">
                    <span className="text-[#555] italic">No open questions.</span>
                  </div>
                ) : (
                  report.unknowns.map((u) => (
                    <div key={u.slice(0, 64)} className="flex items-start gap-2 border border-black bg-[#f5f0e8] p-2.5">
                      <HelpCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#e6b800]" />
                      <span className="leading-snug text-black">{u}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </section>
        </div>

        {/* Right column (5 cols) */}
        <div className="flex flex-col gap-6 xl:col-span-5">
          {/* Graphify topology (probe + iframe) */}
          <section className="flex flex-col gap-3 border-2 border-black bg-white p-5 shadow-brutal-lg">
            <div className="flex flex-col gap-1 border-b-2 border-black pb-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileCode2 className="h-5 w-5 text-black" />
                  <h2 className="font-headline text-lg font-bold text-black">Interactive Code Topology</h2>
                </div>
                <span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold">
                  {graphifyMeta
                    ? (graphifyMeta.available
                      ? `${graphifyMeta.files} FILES · ${graphifyMeta.symbols} SYMBOLS · ${graphifyMeta.edges} EDGES`
                      : 'GRAPH UNAVAILABLE')
                    : 'GRAPH UNAVAILABLE'}
                </span>
              </div>
              <p className="font-body text-xs text-[#4a4a4a]">Live AST cluster and call graph dependency visualisation</p>
            </div>
            <div id="repository-graph" className="overflow-hidden border-2 border-black bg-[#faf9f5] shadow-brutal-sm scroll-mt-20">
              <div className="flex items-center justify-between border-b-2 border-black bg-white px-3 py-2 font-mono text-xs">
                <div className="flex items-center gap-1.5">
                  <button type="button" className="border border-black bg-black px-2.5 py-1 font-bold text-white">
                    Code Graph (Active)
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      const iframe = document.querySelector<HTMLIFrameElement>('#repository-graph iframe');
                      if (iframe) iframe.src = `${getGraphifyUrl(report.investigation_id)}#tree`;
                    }}
                    className="border border-black bg-white px-2.5 py-1 font-bold text-black hover:bg-[#f5f0e8]"
                  >
                    AST Tree View
                  </button>
                </div>
                <button
                  type="button"
                  onClick={() => setTopologyFull(true)}
                  disabled={!graphifySrc}
                  title={graphifySrc ? 'Expand the topology to fullscreen' : 'Topology not generated yet'}
                  className="flex items-center gap-1 border-2 border-black bg-white px-2.5 py-1 font-mono text-[11px] font-bold text-black shadow-brutal-sm transition-all hover:bg-[#ffcc00] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none disabled:cursor-not-allowed disabled:opacity-60 disabled:shadow-none disabled:hover:bg-white"
                >
                  <MaterialIcon name="open_fullscreen" className="text-[14px]" />
                  Fullscreen
                </button>
              </div>
              <div className="relative flex h-[420px] w-full items-center justify-center overflow-hidden">
                <GraphView src={graphifySrc} />
              </div>
            </div>
          </section>

          {/* Topology fullscreen overlay */}
          {topologyFull && (
            <div
              role="dialog"
              aria-modal="true"
              aria-label="Interactive code topology, fullscreen"
              className="fixed inset-8 z-50 flex flex-col border-2 border-black bg-white shadow-brutal-lg"
            >
              <div className="flex items-center justify-between border-b-2 border-black bg-white px-3 py-2 font-mono text-xs">
                <span className="font-bold">Interactive Code Topology — fullscreen</span>
                <button
                  type="button"
                  onClick={() => setTopologyFull(false)}
                  title="Close fullscreen (Esc)"
                  aria-label="Close fullscreen"
                  className="flex items-center gap-1 border-2 border-black bg-white px-2.5 py-1 font-bold text-black shadow-brutal-sm transition-all hover:bg-[#ffcc00] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
                >
                  <MaterialIcon name="close_fullscreen" className="text-[14px]" />
                  Close
                </button>
              </div>
              <div className="flex-1 overflow-hidden bg-[#faf9f5]">
                <GraphView src={graphifySrc} />
              </div>
            </div>
          )}

          {/* Test runs */}
          <section className="flex flex-col gap-3 border-2 border-black bg-white p-5 shadow-brutal-lg">
            <SectionHeader icon={<FlaskConical className="h-5 w-5" />} title="Test Runs" count={report.test_runs.length} />
            {report.test_runs.length === 0 ? (
              <p className="font-body text-xs italic text-[#555]">No tests were run.</p>
            ) : (
              <div className="space-y-3">
                {report.test_runs.map((run) => <TestRunItem key={`${run.command}:${run.started_at ?? ''}`} run={run} />)}
              </div>
            )}
          </section>

          {/* Limitations — always visible */}
          <div className="border-2 border-black bg-[#ffdad6] p-5 shadow-brutal">
            <SectionHeader icon={<ShieldAlert className="h-4 w-4 text-[#e63b2e]" />} title="Limitations & Caveats" count={report.limitations.length} />
            <div className="space-y-2">
              {report.limitations.length === 0 ? (
                <p className="font-body text-sm text-[#555]">No limitations reported.</p>
              ) : (
                report.limitations.map((l) => (
                  <div key={l.slice(0, 64)} className="flex items-start gap-2 font-body text-sm text-black">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#e63b2e]" />
                    {l}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Historical evidence (full width, attached at bottom) */}
      <section className="mb-6 flex flex-col gap-4 border-2 border-black bg-white p-5 shadow-brutal-lg">
        <div className="flex items-center justify-between border-b-2 border-black pb-3">
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-black" />
            <h2 className="font-headline text-lg font-bold text-black">Historical Evidence Correlated</h2>
          </div>
          <span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-mono text-xs font-bold">
            {report.retrieval?.embedding_backend ? `HYBRID · ${report.retrieval.embedding_backend}` : 'HYBRID'}
          </span>
        </div>
        {report.history_matches.length === 0 ? (
          <p className="font-body text-xs italic text-[#555]">No similar historical reports found.</p>
        ) : (
          <div className="flex flex-col gap-3">
            {report.history_matches.map((match) => (
              <div key={match.record_id} className="flex flex-col gap-3 border-2 border-black bg-white p-4 shadow-brutal-sm">
                <div className="flex flex-wrap items-center gap-2">
                  {match.synthetic === true && (
                    <span className="border-2 border-black bg-[#ffcc00] px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-black">
                      SYNTHETIC SEED
                    </span>
                  )}
                  {match.synthetic === false && (
                    <span className="border-2 border-black bg-[#d1fae5] px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-black">
                      LIVE RECORD
                    </span>
                  )}
                  <span className="border-2 border-black bg-white px-1.5 py-0.5 font-mono text-xs font-bold text-black">
                    Relevance: {match.score.toFixed(2)}
                  </span>
                </div>
                <div>
                  <h3 className="font-headline text-sm font-bold text-black">{match.title}</h3>
                  <p className="font-mono text-xs text-[#555]">
                    Source: {match.source_type} · {match.record_id}
                  </p>
                </div>
                <div className="border-2 border-black bg-[#f5f0e8] p-3 font-mono text-xs">
                  <div className="text-[#555] pb-1">// {match.source_url ?? 'no source url'}</div>
                  <div className="font-body text-black">{match.snippet}</div>
                </div>
                {match.affected_files.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 font-mono text-xs text-[#555]">
                    <span className="font-bold text-black">Affected:</span>
                    {match.affected_files.map((f) => (
                      <span key={f} className="border border-black bg-white px-1.5 py-0.5 font-bold text-black">
                        {f}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* LLM telemetry (real calls only) */}
      {report.llm_calls && report.llm_calls.length > 0 && (
        <section className="mb-6 flex flex-col gap-3 border-2 border-black bg-white p-5 shadow-brutal-lg">
          <div className="flex items-center gap-2 border-b-2 border-black pb-3">
            <MaterialIcon name="psychology" className="text-[20px] text-black" />
            <h2 className="font-headline text-lg font-bold text-black">LLM Telemetry (real calls)</h2>
          </div>
          <div className="flex flex-col gap-2 font-mono text-xs">
            {report.llm_calls.map((c, i) => (
              <div key={i} className="flex flex-wrap items-center gap-3 border border-black bg-[#f5f0e8] p-2.5">
                <span className="font-bold text-black">{c.provider}</span>
                <span className="text-[#555]">{c.model}</span>
                <span className="font-bold text-[#0055ff]">{Math.round(c.latency_ms)}ms</span>
                {c.prompt_tokens !== null && <span className="text-[#555]">in:{c.prompt_tokens}</span>}
                {c.completion_tokens !== null && <span className="text-[#555]">out:{c.completion_tokens}</span>}
                <span className={c.succeeded ? 'text-[#10b981]' : 'text-[#e63b2e]'}>{c.succeeded ? 'OK' : 'FAILED'}</span>
                {c.error && <span className="text-[#e63b2e]">{c.error}</span>}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Copy button row */}
      <div className="mt-6">
        <CopyButton text={reportText} />
      </div>
    </div>
  );
}
