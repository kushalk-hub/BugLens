import { cn } from '@/lib/utils';
import type { InvestigationStatus, StepStatus, VerificationStatus, TestOutcome, ReviewDecision } from '@/types';

type AnyStatus = InvestigationStatus | StepStatus | VerificationStatus | TestOutcome | ReviewDecision;

const statusConfig: Record<string, { label: string; classes: string; dot?: string }> = {
  // Investigation / Step statuses
  PENDING: { label: 'Pending', classes: 'bg-text-dim/30 text-text-muted border-text-dim/40', dot: 'bg-text-muted' },
  RUNNING: { label: 'Running', classes: 'bg-status-running/15 text-status-running border-status-running/30', dot: 'bg-status-running animate-pulse' },
  DONE: { label: 'Done', classes: 'bg-status-completed/15 text-status-completed border-status-completed/30', dot: 'bg-status-completed' },
  COMPLETED: { label: 'Completed', classes: 'bg-status-completed/15 text-status-completed border-status-completed/30', dot: 'bg-status-completed' },
  FAILED: { label: 'Failed', classes: 'bg-status-failed/15 text-status-failed border-status-failed/30', dot: 'bg-status-failed' },
  BLOCKED: { label: 'Blocked', classes: 'bg-status-blocked/15 text-status-blocked border-status-blocked/30', dot: 'bg-status-blocked' },
  NEEDS_REVIEW: { label: 'Needs Review', classes: 'bg-status-needs_review/15 text-status-needs_review border-status-needs_review/30', dot: 'bg-status-needs_review' },
  SKIPPED: { label: 'Skipped', classes: 'bg-text-dim/20 text-text-muted border-text-dim/30', dot: 'bg-text-muted' },
  // Verification
  VERIFIED: { label: 'Verified', classes: 'bg-status-completed/15 text-status-completed border-status-completed/30', dot: 'bg-status-completed' },
  NOT_VERIFIED: { label: 'Not Verified', classes: 'bg-status-failed/15 text-status-failed border-status-failed/30', dot: 'bg-status-failed' },
  // Test outcome
  PASSED: { label: 'Passed', classes: 'bg-status-completed/15 text-status-completed border-status-completed/30', dot: 'bg-status-completed' },
  NOT_RUN: { label: 'Not Run', classes: 'bg-text-dim/20 text-text-muted border-text-dim/30', dot: 'bg-text-muted' },
  INCONCLUSIVE: { label: 'Inconclusive', classes: 'bg-status-blocked/15 text-status-blocked border-status-blocked/30', dot: 'bg-status-blocked' },
  // Review decision
  APPROVED: { label: 'Approved', classes: 'bg-status-completed/15 text-status-completed border-status-completed/30', dot: 'bg-status-completed' },
  REJECTED: { label: 'Rejected', classes: 'bg-status-failed/15 text-status-failed border-status-failed/30', dot: 'bg-status-failed' },
  CHANGES_REQUESTED: { label: 'Changes Requested', classes: 'bg-status-blocked/15 text-status-blocked border-status-blocked/30', dot: 'bg-status-blocked' },
};

interface StatusBadgeProps {
  status: AnyStatus;
  showDot?: boolean;
  size?: 'sm' | 'md';
  className?: string;
}

export function StatusBadge({ status, showDot = true, size = 'sm', className }: StatusBadgeProps) {
  const config = statusConfig[status] ?? { label: status, classes: 'bg-text-dim/20 text-text-muted border-text-dim/30', dot: 'bg-text-muted' };

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border font-medium uppercase tracking-wide',
        size === 'sm' ? 'px-2 py-0.5 text-[10px]' : 'px-3 py-1 text-xs',
        config.classes,
        className
      )}
    >
      {showDot && (
        <span className={cn('rounded-full shrink-0', size === 'sm' ? 'w-1.5 h-1.5' : 'w-2 h-2', config.dot)} />
      )}
      {config.label}
    </span>
  );
}
