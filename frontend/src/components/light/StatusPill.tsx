import { cn } from '@/lib/utils';

const toneClasses: Record<string, string> = {
  DONE: 'bg-black text-white border-black',
  COMPLETED: 'bg-black text-white border-black',
  RUNNING: 'bg-[#ffcc00] text-black border-black',
  PENDING: 'bg-[#e8e3da] text-[#4a4a4a] border-[#d0cbc3]',
  QUEUED: 'bg-[#e8e3da] text-[#4a4a4a] border-[#d0cbc3]',
  LOCKED: 'bg-[#e8e3da] text-[#4a4a4a] border-[#d0cbc3]',
  SKIPPED: 'bg-[#e8e3da] text-[#4a4a4a] border-[#d0cbc3]',
  FAILED: 'bg-[#e63b2e] text-white border-black',
  BLOCKED: 'bg-[#e63b2e] text-white border-black',
  NEEDS_REVIEW: 'bg-[#ffcc00] text-black border-black',
};

export function StatusPill({ status, className }: { status: string; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 border-2 px-2 py-0.5 font-mono text-[11px] font-bold uppercase shadow-brutal-sm',
        toneClasses[status] ?? toneClasses.PENDING,
        className
      )}
    >
      {status}
    </span>
  );
}
