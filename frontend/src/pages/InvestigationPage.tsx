import { useParams, Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { ArrowLeft, ExternalLink, Copy, RefreshCw, FileBarChart2 } from 'lucide-react';
import { useInvestigation } from '@/hooks/useInvestigation';
import { StatusBadge } from '@/components/StatusBadge';
import { StepList } from '@/components/StepList';
import { ErrorBanner } from '@/components/ErrorBanner';
import { Spinner } from '@/components/Spinner';
import { cn } from '@/lib/utils';
import { getRememberedInvestigations } from '@/services/investigations';

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text).catch(() => {});
}

function formatDateTime(iso: string) {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

export function InvestigationPage() {
  const { id } = useParams<{ id: string }>();
  const investigationId = id ?? '';
  const { data, error, loading, refresh } = useInvestigation(investigationId);
  const [reportTitle, setReportTitle] = useState('');
  useEffect(() => {
    setReportTitle(getRememberedInvestigations().find((item) => item.id === investigationId)?.title ?? '');
  }, [investigationId]);

  if (loading && !data) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <Spinner size="lg" />
        <p className="text-sm text-text-muted">Loading investigation...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 max-w-2xl mx-auto">
        <Link to="/investigations" className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-primary mb-4 transition-colors">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to investigations
        </Link>
        <ErrorBanner
          error={error}
          onRetry={refresh}
        />
        {error.status === 404 && (
          <p className="mt-3 text-sm text-text-muted text-center">Investigation not found. Check the ID and try again.</p>
        )}
      </div>
    );
  }

  if (!data) return null;

  const isTerminal = data.status !== 'RUNNING' && data.status !== 'PENDING';
  const doneSteps = data.steps.filter((s) => s.status === 'DONE').length;
  const totalSteps = data.steps.length;
  const progress = totalSteps > 0 ? (doneSteps / totalSteps) * 100 : 0;

  return (
    <div className="p-6 max-w-3xl mx-auto animate-fade-in space-y-5">
      {/* Breadcrumb */}
      <Link to="/investigations" className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-primary transition-colors">
        <ArrowLeft className="w-3.5 h-3.5" /> All Investigations
      </Link>

      {/* Header card */}
      <div className="rounded-lg border border-border bg-bg-card p-5 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0 space-y-2">
            {reportTitle && <h1 className="text-lg font-semibold leading-snug text-text-primary">{reportTitle}</h1>}
            <div className="flex items-center gap-2 flex-wrap">
              <StatusBadge status={data.status} size="md" />
              {data.verification_status && (
                <StatusBadge status={data.verification_status} size="md" />
              )}
              {loading && (
                <span className="flex items-center gap-1 text-[10px] text-status-running">
                  <Spinner size="sm" /> Polling...
                </span>
              )}
            </div>
            <div className="flex items-center gap-2 font-mono text-xs text-text-muted">
              <span className="truncate max-w-xs">{data.id}</span>
              <button
                onClick={() => copyToClipboard(data.id)}
                className="text-text-muted hover:text-accent-green transition-colors shrink-0"
                title="Copy ID"
              >
                <Copy className="w-3 h-3" />
              </button>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={refresh}
              className="p-1.5 rounded border border-border text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors"
              title="Refresh"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Repo / commit */}
        {(data.repo_url || data.commit_sha) && (
          <div className="flex flex-wrap gap-3 text-xs text-text-secondary">
            {data.repo_url && (
              <a
                href={data.repo_url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 hover:text-accent-green transition-colors font-mono"
              >
                <ExternalLink className="w-3 h-3" />
                {data.repo_url.replace(/^https?:\/\//, '')}
              </a>
            )}
            {data.commit_sha && (
              <span className="flex items-center gap-1 font-mono bg-bg-elevated border border-border px-2 py-0.5 rounded text-[10px]">
                @ {data.commit_sha}
              </span>
            )}
          </div>
        )}

        {/* Timestamps */}
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div>
            <span className="text-text-muted">Started: </span>
            <span className="text-text-secondary">{formatDateTime(data.created_at)}</span>
          </div>
          <div>
            <span className="text-text-muted">Updated: </span>
            <span className="text-text-secondary">{formatDateTime(data.updated_at)}</span>
          </div>
        </div>
      </div>

      {/* Progress */}
      {totalSteps > 0 && (
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-text-secondary font-medium">Investigation Progress</span>
            <span className="font-mono text-text-muted">{doneSteps} / {totalSteps} steps</span>
          </div>
          <div className="h-1.5 rounded-full bg-border overflow-hidden">
            <div
              className={cn(
                'h-full rounded-full transition-all duration-700',
                data.status === 'FAILED' ? 'bg-status-failed' :
                data.status === 'COMPLETED' ? 'bg-accent-green shadow-glow-green-sm' : 'bg-status-running'
              )}
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Steps */}
      <div className="rounded-lg border border-border bg-bg-card p-5">
        <h2 className="text-sm font-semibold text-text-primary mb-4">Investigation Steps</h2>
        <StepList steps={data.steps} />
      </div>

      {/* Report link */}
      {isTerminal && (
        <div className={cn(
          'rounded-lg border p-4 flex items-center justify-between gap-4',
          data.status === 'COMPLETED' || data.status === 'NEEDS_REVIEW'
            ? 'border-accent-green/25 bg-accent-green/5'
            : 'border-border bg-bg-card'
        )}>
          <div>
            <p className="text-sm font-medium text-text-primary">Investigation complete</p>
            <p className="text-xs text-text-muted mt-0.5">
              {data.status === 'FAILED'
                ? 'The investigation failed. Some evidence may still be available.'
                : 'View the full evidence report with hypotheses, code locations, and test results.'}
            </p>
          </div>
          <Link
            to={`/investigations/${data.id}/report`}
            className="flex items-center gap-2 rounded-lg bg-accent-green px-4 py-2 text-sm font-semibold text-bg-base hover:bg-accent-green-dim shadow-glow-green-sm transition-all shrink-0"
          >
            <FileBarChart2 className="w-4 h-4" />
            View Report
          </Link>
          <Link
            to={`/graph?investigation_id=${encodeURIComponent(data.id)}`}
            className="rounded-lg border border-border px-4 py-2 text-sm font-semibold text-text-primary hover:border-accent-green/40 transition-all shrink-0"
          >
            View Code Graph
          </Link>
        </div>
      )}
    </div>
  );
}
