import { cn } from '@/lib/utils';

interface SyntheticTagProps {
  synthetic: boolean;
  className?: string;
}

export function SyntheticTag({ synthetic, className }: SyntheticTagProps) {
  if (!synthetic) return null;
  return (
    <span
      title="This record was synthetically generated for demonstration purposes"
      className={cn(
        'inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
        'bg-amber-950/50 text-amber-400 border border-amber-800/40',
        className
      )}
    >
      <span className="w-1.5 h-1.5 rounded-full bg-amber-400 opacity-80" />
      Synthetic
    </span>
  );
}
