import { cn } from '@/lib/utils';

export function Spinner({ className, size = 'md' }: { className?: string; size?: 'sm' | 'md' | 'lg' }) {
  const sizes = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-10 h-10' };
  return (
    <div
      role="status"
      aria-label="Loading"
      className={cn(
        'relative inline-flex items-center justify-center',
        sizes[size],
        className
      )}
    >
      <div className={cn('rounded-full border-2 border-border animate-spin-slow', sizes[size],
        'border-t-accent-green border-r-accent-green border-b-transparent border-l-transparent'
      )} />
    </div>
  );
}
