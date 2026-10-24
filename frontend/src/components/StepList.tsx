import { useState } from 'react';
import { cn } from '@/lib/utils';
import type { InvestigationStep } from '@/types';
import { CheckCircle2, Circle, Loader2, XCircle, SkipForward, ChevronDown, Clock } from 'lucide-react';

const stepIcons: Record<string, React.ReactNode> = {
  PENDING: <Circle className="w-4 h-4 text-text-muted" />,
  RUNNING: <Loader2 className="w-4 h-4 text-status-running animate-spin" />,
  DONE: <CheckCircle2 className="w-4 h-4 text-status-completed" />,
  FAILED: <XCircle className="w-4 h-4 text-status-failed" />,
  SKIPPED: <SkipForward className="w-4 h-4 text-text-muted" />,
};

function formatDuration(started: string | null, finished: string | null): string | null {
  if (!started || !finished) return null;
  const ms = new Date(finished).getTime() - new Date(started).getTime();
  if (Number.isNaN(ms)) return null;
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

function formatDateTime(iso: string | null): string | null {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleString();
}

interface StepListProps {
  steps: InvestigationStep[];
}

export function StepList({ steps }: StepListProps) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  if (steps.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-text-muted text-sm">
        <Circle className="w-8 h-8 mb-2 opacity-30" />
        <p>No investigation steps yet.</p>
      </div>
    );
  }

  const toggle = (index: number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  };

  return (
    <ol className="space-y-0">
      {steps.map((step, i) => {
        const duration = formatDuration(step.started_at, step.finished_at);
        const isLast = i === steps.length - 1;
        const isOpen = expanded.has(i);
        const started = formatDateTime(step.started_at);
        const finished = formatDateTime(step.finished_at);
        const hasDetail = Boolean(started || finished || duration || step.error);

        return (
          <li key={`${step.name}-${i}`} className="relative flex gap-3">
            {/* Connector line */}
            {!isLast && (
              <div className="absolute left-[7px] top-6 bottom-0 w-px bg-border" />
            )}

            {/* Icon */}
            <div className="relative z-10 mt-0.5 flex-shrink-0 w-4 flex items-start justify-center pt-1">
              {stepIcons[step.status] ?? stepIcons['PENDING']}
            </div>

            {/* Content */}
            <div className={cn(
              'flex-1 pb-4 min-w-0',
              step.status === 'RUNNING' && 'text-text-primary',
              step.status === 'DONE' && 'text-text-secondary',
              step.status === 'PENDING' && 'text-text-muted',
              step.status === 'FAILED' && 'text-red-300',
              step.status === 'SKIPPED' && 'text-text-muted opacity-60',
            )}>
              <button
                type="button"
                onClick={() => toggle(i)}
                aria-expanded={isOpen}
                className="w-full flex items-start justify-between gap-2 text-left rounded hover:bg-bg-hover/50 px-1 -mx-1 py-0.5 transition-colors"
              >
                <span className={cn(
                  'text-sm leading-relaxed',
                  step.status === 'RUNNING' && 'font-medium'
                )}>
                  {step.name}
                </span>
                <span className="flex items-center gap-2 shrink-0 mt-0.5">
                  {duration && (
                    <span className="text-xs text-text-muted font-mono">{duration}</span>
                  )}
                  <ChevronDown className={cn(
                    'w-3.5 h-3.5 text-text-muted transition-transform',
                    isOpen && 'rotate-180'
                  )} />
                </span>
              </button>

              {isOpen && (
                <div className="mt-2 ml-1 rounded-md border border-border bg-bg-base px-3 py-2.5 text-xs space-y-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-text-muted">Status:</span>
                    <span className="font-mono font-semibold">{step.status}</span>
                  </div>
                  {started && (
                    <div className="flex items-center gap-2">
                      <Clock className="w-3 h-3 text-text-muted" />
                      <span className="text-text-muted">Started:</span>
                      <span className="font-mono text-text-secondary">{started}</span>
                    </div>
                  )}
                  {finished && (
                    <div className="flex items-center gap-2">
                      <Clock className="w-3 h-3 text-text-muted" />
                      <span className="text-text-muted">Finished:</span>
                      <span className="font-mono text-text-secondary">{finished}</span>
                    </div>
                  )}
                  {duration && (
                    <div className="flex items-center gap-2">
                      <span className="text-text-muted">Duration:</span>
                      <span className="font-mono text-text-secondary">{duration}</span>
                    </div>
                  )}
                  {!hasDetail && (
                    <p className="text-text-muted italic">No details available yet.</p>
                  )}
                </div>
              )}

              {step.error && (
                <div className="mt-1.5 rounded border border-red-900/40 bg-red-950/30 px-3 py-2 text-xs text-red-300 font-mono">
                  {step.error}
                </div>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
