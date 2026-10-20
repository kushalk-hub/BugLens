import { forwardRef } from 'react';
import { cn } from '@/lib/utils';

type BrutalVariant = 'purple' | 'primary-green' | 'ghost' | 'red';

const variantClasses: Record<BrutalVariant, string> = {
  purple: 'bg-purple-500 text-white hover:bg-purple-400 border-purple-500',
  'primary-green':
    'bg-accent-green text-bg-base hover:bg-accent-green-dim border-accent-green shadow-glow-green-sm',
  ghost: 'bg-transparent text-text-secondary border-border hover:text-text-primary hover:border-border-bright/30',
  red: 'bg-status-failed text-white hover:opacity-90 border-status-failed',
};

export interface BrutalButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: BrutalVariant;
}

export const BrutalButton = forwardRef<HTMLButtonElement, BrutalButtonProps>(
  ({ variant = 'ghost', className, type = 'button', ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(
        'inline-flex items-center gap-1.5 rounded-md border px-3.5 py-2 text-xs font-semibold',
        'transition-all hover:-translate-y-px',
        'active:translate-x-[2px] active:translate-y-[2px] active:shadow-none',
        'disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:translate-y-0',
        variantClasses[variant],
        className
      )}
      {...props}
    />
  )
);
BrutalButton.displayName = 'BrutalButton';
