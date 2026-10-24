import { cn } from '@/lib/utils';

const TONES: Record<string, string> = {
  DONE: 'bg-[#10b981] text-black',
  COMPLETED: 'bg-[#10b981] text-black',
  PASSED: 'bg-[#10b981] text-black',
  APPROVED: 'bg-[#10b981] text-black',
  VERIFIED: 'bg-[#10b981] text-black',
  RUNNING: 'bg-[#00b4d8] text-black',
  QUEUED: 'bg-[#ffcc00] text-black',
  PENDING: 'bg-[#e5ded1] text-black',
  LOCKED: 'bg-[#e5ded1] text-black',
  NOT_RUN: 'bg-[#e5ded1] text-black',
  FAILED: 'bg-[#e63b2e] text-white',
  REJECTED: 'bg-[#e63b2e] text-white',
  NOT_VERIFIED: 'bg-[#e63b2e] text-white',
  BLOCKED: 'bg-[#ff8c42] text-black',
  INCONCLUSIVE: 'bg-[#ff8c42] text-black',
  NEEDS_REVIEW: 'bg-[#ffcc00] text-black',
  CHANGES_REQUESTED: 'bg-[#ffcc00] text-black',
  SKIPPED: 'bg-[#e5ded1] text-black',
};

const FALLBACK = 'bg-white text-black';

export interface StatusPillProps {
  status: string;
  className?: string;
}

/**
 * Light-system status chip. Always renders the exact backend enum text so the
 * UI never paraphrases a state it received.
 */
export function StatusPill({ status, className }: StatusPillProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center border-2 border-black px-2 py-0.5 font-headline text-[11px] font-bold uppercase tracking-wider shadow-brutal-sm',
        TONES[status] ?? FALLBACK,
        className
      )}
    >
      {status}
    </span>
  );
}
