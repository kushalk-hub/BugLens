export type Tone = 'neutral' | 'running' | 'success' | 'danger' | 'warning' | 'info';

const STATUS_TONES: Record<string, Tone> = {
  // Pipeline states
  DONE: 'neutral',
  COMPLETED: 'success',
  RUNNING: 'running',
  PENDING: 'neutral',
  QUEUED: 'neutral',
  LOCKED: 'neutral',
  SKIPPED: 'neutral',
  FAILED: 'danger',
  BLOCKED: 'danger',
  NEEDS_REVIEW: 'warning',
  // Verification & review
  VERIFIED: 'success',
  NOT_VERIFIED: 'danger',
  NOT_RUN: 'neutral',
  INCONCLUSIVE: 'warning',
  PASSED: 'success',
  APPROVED: 'success',
  REJECTED: 'danger',
  CHANGES_REQUESTED: 'warning',
  NOT_STARTED: 'neutral',
  // Health
  OK: 'success',
  DEGRADED: 'warning',
  DOWN: 'danger',
  ONLINE: 'success',
  OFFLINE: 'danger',
  CONFIGURED: 'success',
  READY: 'success',
  HIGH: 'danger',
  CRITICAL: 'danger',
  MEDIUM: 'warning',
  LOW: 'info',
};

export function toneForStatus(status: string): Tone {
  return STATUS_TONES[status.toUpperCase().replace(/[ _-]+/g, '_')] ?? 'neutral';
}

export function formatStatus(status: string): string {
  return status.replace(/[_-]+/g, ' ').toUpperCase();
}
