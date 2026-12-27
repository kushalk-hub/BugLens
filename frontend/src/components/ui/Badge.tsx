import { cn } from '@/lib/utils';

type Tone = 'neutral' | 'running' | 'success' | 'danger' | 'warning' | 'info';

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

const TONE_CLASSES: Record<Tone, string> = {
  neutral: 'bg-bg-elevated text-ink-secondary border-border-subtle',
  running: 'bg-accent-yellow-soft text-ink border-[#c9a300]',
  success: 'bg-accent-green-soft text-[#0b5b43] border-[#8fd4bb]',
  danger: 'bg-accent-red-soft text-[#8f241c] border-[#e8a39d]',
  warning: 'bg-accent-yellow-soft text-[#7a5000] border-[#d9b84a]',
  info: 'bg-[#eaf1ff] text-[#003aa3] border-[#b5ccf5]',
};

const DOT_CLASSES: Record<Tone, string> = {
  neutral: 'bg-ink-muted',
  running: 'bg-[#a38300]',
  success: 'bg-accent-green',
  danger: 'bg-accent-red',
  warning: 'bg-[#a36b00]',
  info: 'bg-accent-blue',
};

export function toneForStatus(status: string): Tone {
  return STATUS_TONES[status.toUpperCase().replace(/[ _-]+/g, '_')] ?? 'neutral';
}

export function formatStatus(status: string): string {
  return status.replace(/[_-]+/g, ' ').toUpperCase();
}

export function Badge({
  children,
  tone = 'neutral',
  className,
}: {
  children: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 border px-2 py-0.5 font-mono text-[11px] font-bold uppercase leading-4',
        TONE_CLASSES[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function StatusBadge({
  status,
  label,
  dot = false,
  className,
}: {
  status: string;
  label?: string;
  dot?: boolean;
  className?: string;
}) {
  const tone = toneForStatus(status);
  return (
    <Badge tone={tone} className={className}>
      {dot && <span aria-hidden className={cn('h-1.5 w-1.5 shrink-0 rounded-full', DOT_CLASSES[tone])} />}
      <span>{label ?? formatStatus(status)}</span>
    </Badge>
  );
}

/** Drop-in replacement for the legacy StatusPill, with full status coverage. */
export function StatusPill({ status, className }: { status: string; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 border-2 px-2 py-0.5 font-mono text-[11px] font-bold uppercase shadow-brutal-sm',
        ({
          neutral: 'bg-bg-elevated text-ink-secondary border-border-subtle',
          running: 'bg-accent-yellow text-black border-black',
          success: 'bg-accent-green-soft text-[#0b5b43] border-[#0f7a58]',
          danger: 'bg-accent-red text-white border-black',
          warning: 'bg-accent-yellow text-black border-black',
          info: 'bg-[#eaf1ff] text-[#003aa3] border-black',
        } as Record<Tone, string>)[toneForStatus(status)],
        className
      )}
    >
      {status}
    </span>
  );
}
