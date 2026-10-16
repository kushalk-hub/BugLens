import { useEffect, useRef, useState } from 'react';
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
  GitCommit,
} from 'lucide-react';
import { getReport } from '@/services/investigations';
import { ApiError } from '@/services/apiClient';
import { StatusBadge } from '@/components/StatusBadge';
import { EvidenceCard } from '@/components/EvidenceCard';
import { ErrorBanner } from '@/components/ErrorBanner';
import { Spinner } from '@/components/Spinner';
import { GraphView } from '@/components/GraphView';
import type { ReportResponse, Hypothesis, CodeLocation, TestRun } from '@/types';
import { cn } from '@/lib/utils';

const hypothesisStatusColors: Record<string, string> = {
  PROPOSED: 'text-amber-400 border-amber-800/40 bg-amber-950/20',
  SUPPORTED: 'text-accent-green border-accent-green/30 bg-accent-green/10',
  CONTRADICTED: 'text-red-400 border-red-900/40 bg-red-950/20',
  UNKNOWN: 'text-text-muted border-border bg-bg-elevated',
};

function SectionHeader({ icon, title, count }: { icon: React.ReactNode; title: string; count?: number }) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <span className="text-accent-green">{icon}</span>
      <h2 className="text-sm font-semibold text-text-primary">{title}</h2>
      {count !== undefined && (
        <span className="text-xs text-text-muted bg-bg-elevated border border-border rounded-full px-2 py-0.5 font-mono">
          {count}
        </span>
      )}
    </div>
  );
}

function HypothesisItem({ h }: { h: Hypothesis }) {
  return (
    <div className={cn(
      'rounded-lg border p-3 flex flex-col gap-2',
      hypothesisStatusColors[h.status] ?? hypothesisStatusColors.UNKNOWN
    )}>
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm text-text-primary flex-1">{h.statement}</p>
        <span className={cn(
          'text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded border shrink-0',
          hypothesisStatusColors[h.status]
        )}>
          {h.status}
        </span>
      </div>
      {h.confidence !== null && (
        <div className="flex items-center gap-2">
          <span className="text-[10px] text-text-muted">Confidence</span>
          <div className="flex-1 h-1 rounded-full bg-border/50 overflow-hidden">
            <div className="h-full rounded-full bg-current opacity-60 transition-all" style={{ width: `${h.confidence * 100}%` }} />
          </div>
          <span className="text-[10px] font-mono">{Math.round(h.confidence * 100)}%</span>
        </div>
      )}
    </div>
  );
}

function CodeLocationItem({ loc }: { loc: CodeLocation }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-md border border-border bg-bg-base p-3 hover:border-border-bright/20 transition-colors">
      <div className="flex items-center gap-2 flex-wrap">
        <span className="font-mono text-xs text-accent-green/80 bg-bg-elevated border border-border px-2 py-0.5 rounded">
          {loc.file_path}
          {loc.start_line && `:${loc.start_line}`}
          {loc.end_line && loc.end_line !== loc.start_line ? `–${loc.end_line}` : ''}
        </span>
        {loc.symbol && (
          <span className="font-mono text-xs text-text-secondary">{loc.symbol}</span>
        )}
      </div>
      <p className="text-xs text-text-secondary">{loc.reason}</p>
    </div>
  );
}

function TestRunItem({ run }: { run: TestRun }) {
  const [showLogs, setShowLogs] = useState(false);
  return (
    <div className="rounded-lg border border-border bg-bg-card overflow-hidden">
      <div className="flex items-center justify-between gap-2 px-4 py-3 border-b border-border">
        <div className="flex items-center gap-2 flex-wrap min-w-0">
          <StatusBadge status={run.outcome} size="md" />
          <span className="font-mono text-xs text-text-secondary truncate">{run.command}</span>
        </div>
        <div className="flex items-center gap-3 text-xs text-text-muted shrink-0">
          {run.duration_ms !== null && <span>{run.duration_ms}ms</span>}
          {run.exit_code !== null && <span className="font-mono">exit:{run.exit_code}</span>}
        </div>
      </div>
      <div className="px-4 py-3 grid grid-cols-3 gap-2 text-xs">
        <div className="text-center">
          <div className="text-status-completed font-bold text-base">{run.passed ?? '—'}</div>
          <div className="text-text-muted">Passed</div>
        </div>
        <div className="text-center">
          <div className="text-status-failed font-bold text-base">{run.failed ?? '—'}</div>
          <div className="text-text-muted">Failed</div>
        </div>
        <div className="text-center">
          <div className="text-text-muted font-bold text-base">{run.skipped ?? '—'}</div>
          <div className="text-text-muted">Skipped</div>
        </div>
      </div>
      {(run.stdout || run.stderr || run.error) && (
        <>
          <div className="border-t border-border px-4 py-2">
            <button onClick={() => setShowLogs(!showLogs)} className="text-xs text-text-muted hover:text-text-primary transition-colors">
              {showLogs ? 'Hide' : 'Show'} logs
            </button>
          </div>
          {showLogs && (
            <div className="px-4 pb-4 space-y-2">
              {run.stdout && (
                <pre className="text-[10px] font-mono text-text-secondary bg-bg-base border border-border rounded p-3 overflow-x-auto max-h-48 overflow-y-auto whitespace-pre-wrap">
                  {run.stdout}
                </pre>
              )}
              {run.stderr && (
                <pre className="text-[10px] font-mono text-red-300 bg-red-950/20 border border-red-900/30 rounded p-3 overflow-x-auto max-h-48 overflow-y-auto whitespace-pre-wrap">
                  {run.stderr}
                </pre>
              )}
              {run.error && (
                <p className="text-xs text-red-400">{run.error}</p>
              )}
            </div>
          )}
        </>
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
        className="flex items-center gap-1 text-xs text-text-muted hover:text-accent-green border border-border hover:border-accent-green/30 px-2 py-1 rounded transition-colors"
      >
        {copied ? <CheckCheck className="w-3 h-3 text-accent-green" /> : <Copy className="w-3 h-3" />}
        {copied ? 'Copied!' : 'Copy report'}
      </button>
      {failed && (
        <span className="text-[10px] text-text-muted">Copy unavailable in this browser.</span>
      )}
    </span>
  );
}

export function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const investigationId = id ?? '';
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const fetchReport = () => {
    if (retryTimer.current) clearTimeout(retryTimer.current);
    setLoading(true);
    setError(null);
    getReport(investigationId)
      .then(setReport)
      .catch((err: ApiError) => {
        setError(err);
        if (err.status === 409) retryTimer.current = setTimeout(fetchReport, 1500);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (investigationId) {
      fetchReport();
    } else {
      setLoading(false);
      setError(new ApiError('VALIDATION_ERROR', 'Missing investigation ID.', 400, [
        { field: 'id', issue: 'No investigation ID in the URL.' },
      ]));
    }
    return () => { if (retryTimer.current) clearTimeout(retryTimer.current); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [investigationId]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <Spinner size="lg" />
        <p className="text-sm text-text-muted">Loading investigation report...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 max-w-3xl mx-auto">
        <Link to={`/investigations/${investigationId}`} className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-primary mb-4 transition-colors">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to investigation
        </Link>
        <ErrorBanner
          error={error}
          onRetry={fetchReport}
        />
        {error.status === 409 && <p className="mt-3 text-center text-sm text-text-muted">Report not ready — investigation still running. Retrying automatically…</p>}
        {error.status === 404 && (
          <p className="mt-3 text-sm text-text-muted text-center">
            Report not ready yet. The investigation may still be running.
          </p>
        )}
      </div>
    );
  }

  if (!report) return null;

  const graphifyTemplate = import.meta.env.VITE_GRAPHIFY_URL_TEMPLATE as string | undefined;
  const graphifySrc = graphifyTemplate
    ? graphifyTemplate.replace('{id}', report.investigation_id)
    : null;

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
    <div className="p-6 max-w-4xl mx-auto animate-fade-in space-y-6">
      {/* Breadcrumb */}
      <Link to={`/investigations/${report.investigation_id}`} className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-primary transition-colors">
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Investigation
      </Link>

      {/* Header */}
      <div className="rounded-xl border border-border bg-bg-card p-6 space-y-4">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div className="space-y-1 min-w-0">
            <div className="text-[10px] text-text-muted uppercase tracking-widest font-semibold">Investigation Report</div>
            <h1 className="text-lg font-bold text-text-primary leading-snug">{report.bug.title}</h1>
          </div>
          <CopyButton text={reportText} />
        </div>

        <p className="text-sm text-text-secondary leading-relaxed">{report.bug.description}</p>

        <div className="flex flex-wrap gap-2">
          <StatusBadge status={report.verification_status} size="md" />
          <StatusBadge status={report.test_outcome} size="md" />
          <StatusBadge status={report.review_decision} size="md" />
        </div>

        <div className="flex flex-wrap gap-4 text-xs text-text-muted">
          {report.commit_sha && (
            <span className="flex items-center gap-1 font-mono bg-bg-base border border-border rounded px-2 py-0.5">
              <GitCommit className="w-3 h-3" />
              {report.commit_sha}
            </span>
          )}
          <span>Generated: {new Date(report.generated_at).toLocaleString()}</span>
          <span className="font-mono">Policy: {report.policy_version}</span>
        </div>
      </div>

      {/* History matches */}
      {report.history_matches.length > 0 && (
        <div className="rounded-lg border border-border bg-bg-card p-5">
          <SectionHeader icon={<BookOpen className="w-4 h-4" />} title="Historical Evidence" count={report.history_matches.length} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {report.history_matches.map((m) => (
              <EvidenceCard key={m.record_id} match={m} />
            ))}
          </div>
        </div>
      )}

      {/* Hypotheses */}
      <div className="rounded-lg border border-border bg-bg-card p-5">
        <SectionHeader icon={<Lightbulb className="w-4 h-4" />} title="Root-Cause Hypotheses" count={report.hypotheses.length} />
        {report.hypotheses.length === 0 ? (
          <p className="text-sm text-text-muted">No hypotheses were generated.</p>
        ) : (
          <div className="space-y-2">
            {report.hypotheses.map((h) => <HypothesisItem key={`${h.status}:${h.statement.slice(0, 48)}`} h={h} />)}
          </div>
        )}
      </div>

      {/* Code locations */}
      <div className="rounded-lg border border-border bg-bg-card p-5">
        <SectionHeader icon={<FileCode2 className="w-4 h-4" />} title="Code Locations" count={report.code_locations.length} />
        {report.code_locations.length === 0 ? (
          <p className="text-sm text-text-muted italic">No code locations identified for this investigation.</p>
        ) : (
          <div className="space-y-2">
            {report.code_locations.map((loc) => (
              <CodeLocationItem key={`${loc.file_path}:${loc.symbol ?? ''}:${loc.start_line ?? ''}`} loc={loc} />
            ))}
          </div>
        )}
      </div>

      {/* Facts / Unknowns side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-lg border border-border bg-bg-card p-5">
          <SectionHeader icon={<CheckCheck className="w-4 h-4" />} title="Confirmed Facts" count={report.facts.length} />
          {report.facts.length === 0 ? (
            <p className="text-sm text-text-muted">No confirmed facts.</p>
          ) : (
            <ul className="space-y-2">
              {report.facts.map((f) => (
                <li key={f.slice(0, 64)} className="flex items-start gap-2 text-sm text-text-secondary">
                  <span className="text-accent-green mt-0.5 shrink-0">✓</span>
                  {f}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-lg border border-border bg-bg-card p-5">
          <SectionHeader icon={<HelpCircle className="w-4 h-4" />} title="Open Questions" count={report.unknowns.length} />
          {report.unknowns.length === 0 ? (
            <p className="text-sm text-text-muted">No open questions.</p>
          ) : (
            <ul className="space-y-2">
              {report.unknowns.map((u) => (
                <li key={u.slice(0, 64)} className="flex items-start gap-2 text-sm text-text-secondary">
                  <span className="text-amber-400 mt-0.5 shrink-0">?</span>
                  {u}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Test runs */}
      <div className="rounded-lg border border-border bg-bg-card p-5">
        <SectionHeader icon={<FlaskConical className="w-4 h-4" />} title="Test Runs" count={report.test_runs.length} />
        {report.test_runs.length === 0 ? (
          <p className="text-sm text-text-muted italic">No tests were run.</p>
        ) : (
          <div className="space-y-3">
            {report.test_runs.map((run) => <TestRunItem key={`${run.command}:${run.started_at ?? ''}`} run={run} />)}
          </div>
        )}
      </div>

      {/* Repository graph */}
      <div className="rounded-lg border border-border bg-bg-card p-5">
        <SectionHeader icon={<FileCode2 className="w-4 h-4" />} title="Repository Graph" />
        <GraphView src={graphifySrc} />
      </div>

      {/* Limitations — always shown */}
      <div className="rounded-lg border border-amber-800/40 bg-amber-950/15 p-5">
        <SectionHeader icon={<ShieldAlert className="w-4 h-4 text-amber-400" />} title="Limitations & Caveats" count={report.limitations.length} />
        <div className="space-y-2">
          {report.limitations.length === 0 ? (
            <p className="text-sm text-amber-300/80">No limitations reported.</p>
          ) : (
            report.limitations.map((l) => (
              <div key={l.slice(0, 64)} className="flex items-start gap-2 text-sm text-amber-200/80">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-400 mt-0.5 shrink-0" />
                {l}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
