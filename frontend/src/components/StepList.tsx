import { cn } from '@/lib/utils';
import type { InvestigationStep } from '@/types';
import { CheckCircle2, Circle, Loader2, XCircle, SkipForward } from 'lucide-react';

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
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

interface StepListProps {
  steps: InvestigationStep[];
}

export function StepList({ steps }: StepListProps) {
  if (steps.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-text-muted text-sm">
        <Circle className="w-8 h-8 mb-2 opacity-30" />
        <p>No investigation steps yet.</p>
      </div>
    );
  }

  return (
    <ol className="space-y-0">
      {steps.map((step, i) => {
        const duration = formatDuration(step.started_at, step.finished_at);
        const isLast = i === steps.length - 1;

        return (
          <li key={i} className="relative flex gap-3">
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
              'flex-1 pb-4',
              step.status === 'RUNNING' && 'text-text-primary',
              step.status === 'DONE' && 'text-text-secondary',
              step.status === 'PENDING' && 'text-text-muted',
              step.status === 'FAILED' && 'text-red-300',
              step.status === 'SKIPPED' && 'text-text-muted opacity-60',
            )}>
              <div className="flex items-start justify-between gap-2">
                <span className={cn(
                  'text-sm leading-relaxed',
                  step.status === 'RUNNING' && 'font-medium'
                )}>
                  {step.name}
                </span>
                {duration && (
                  <span className="text-xs text-text-muted font-mono shrink-0 mt-0.5">{duration}</span>
                )}
              </div>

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
