import { StatusBadge } from '@/components/ui';
import { cn } from '@/lib/utils';
import type { StageState } from '@/services/stageMapping';
import type { StepStatus } from '@/types';

export type DisplayStage = Omit<StageState, 'id'> & { id: string };

export interface StageProcessViewProps {
  stages: DisplayStage[];
  selected: string | null;
  onSelect: (id: string) => void;
}

const CONNECTOR: Record<StepStatus, string> = {
  DONE: 'bg-accent-green',
  RUNNING: 'bg-accent-yellow',
  FAILED: 'bg-accent-red',
  SKIPPED: 'bg-border-subtle',
  PENDING: 'bg-border-subtle',
};

function durationOf(stage: DisplayStage): string | null {
  const start = stage.sourceStep?.started_at;
  const end = stage.sourceStep?.finished_at;
  if (!start || !end) return null;
  const ms = new Date(end).getTime() - new Date(start).getTime();
  if (Number.isNaN(ms) || ms < 0) return null;
  return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`;
}

export function StageProcessView({ stages, selected, onSelect }: StageProcessViewProps) {
  return (
    <ol className="flex flex-col" aria-label="Investigation stages">
      {stages.map((stage, index) => {
        const isSelected = selected === stage.id;
        const isLast = index === stages.length - 1;
        const isRunning = stage.status === 'RUNNING';
        const duration = durationOf(stage);
        return (
          <li key={stage.id} className="flex flex-col">
            <button
              type="button"
              onClick={() => onSelect(stage.id)}
              aria-pressed={isSelected}
              aria-current={isRunning ? 'step' : undefined}
              title={stage.detail ?? stage.label}
              className={cn(
                'flex w-full items-start gap-3 border bg-white p-3 text-left transition-colors',
                isSelected
                  ? 'border-black bg-accent-yellow-soft shadow-brutal-sm'
                  : 'border-border-subtle hover:border-ink hover:bg-bg-elevated/60',
                isRunning && 'border-l-4 border-l-accent-yellow'
              )}
            >
              <span
                aria-hidden
                className={cn(
                  'flex h-6 w-6 shrink-0 items-center justify-center border font-mono text-[11px] font-bold',
                  stage.status === 'DONE'
                    ? 'border-accent-green bg-accent-green text-white'
                    : stage.status === 'FAILED'
                      ? 'border-accent-red bg-accent-red text-white'
                      : isRunning
                        ? 'border-black bg-accent-yellow text-ink'
                        : 'border-border-subtle bg-bg-elevated text-ink-muted'
                )}
              >
                {stage.status === 'DONE' ? '✓' : String(index + 1).padStart(2, '0')}
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-headline text-[13px] font-bold text-ink">{stage.label}</span>
                  <StatusBadge status={stage.status} dot />
                </span>
                <span className="mt-1 block line-clamp-2 font-mono text-[11px] leading-relaxed text-ink-muted">
                  {stage.detail ?? 'No details reported yet.'}
                </span>
                {duration && (
                  <span className="mt-1 block font-mono text-[10px] text-ink-muted">Duration: {duration}</span>
                )}
              </span>
            </button>
            {!isLast && (
              <span aria-hidden className="flex justify-center py-0.5">
                <span className={cn('h-3 w-0.5', CONNECTOR[stage.status])} />
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
