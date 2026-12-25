import { cn } from '@/lib/utils';

const toneClasses: Record<string, string> = {
  PENDING: 'bg-bg-elevated text-text-muted border-border',
  RUNNING: 'bg-status-running/15 text-status-running border-status-running/40',
  DONE: 'bg-accent-green/10 text-accent-green border-accent-green/30',
  COMPLETED: 'bg-accent-green/10 text-accent-green border-accent-green/30',
  FAILED: 'bg-status-failed/10 text-status-failed border-status-failed/40',
  SKIPPED: 'bg-bg-elevated text-text-muted border-border opacity-70',
  BLOCKED: 'bg-severity-high/10 text-severity-high border-severity-high/40',
  NEEDS_REVIEW: 'bg-severity-medium/10 text-severity-medium border-severity-medium/40',
  VERIFIED: 'bg-accent-green/10 text-accent-green border-accent-green/30',
  NOT_VERIFIED: 'bg-status-failed/10 text-status-failed border-status-failed/40',
  PASSED: 'bg-accent-green/10 text-accent-green border-accent-green/30',
  NOT_RUN: 'bg-bg-elevated text-text-muted border-border',
  INCONCLUSIVE: 'bg-severity-medium/10 text-severity-medium border-severity-medium/40',
};

export function StatusPill({ status, className }: { status: string; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[11px] font-bold uppercase',
        toneClasses[status] ?? toneClasses.PENDING,
        className
      )}
    >
      {status.replace(/_/g, ' ')}
    </span>
  );
}
