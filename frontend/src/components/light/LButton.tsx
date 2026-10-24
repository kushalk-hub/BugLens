import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/utils';

export type LButtonVariant = 'yellow' | 'primary' | 'white' | 'black';

export interface LButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: LButtonVariant;
  children?: ReactNode;
}

const VARIANTS: Record<LButtonVariant, string> = {
  yellow: 'border-black bg-[#ffcc00] text-black hover:bg-[#ffd633]',
  primary: 'border-black bg-[#ffcc00] text-black hover:bg-[#ffd633]',
  white: 'border-black bg-white text-black hover:bg-[#f5f0e8]',
  black: 'border-black bg-black text-white hover:bg-[#1a1a1a]',
};

/**
 * Light-system button. Brutalist press-down affordance shared by every CTA:
 * hard shadow that collapses when the control is pressed.
 */
export function LButton({
  variant = 'yellow',
  className,
  type = 'button',
  disabled,
  children,
  ...rest
}: LButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={cn(
        'inline-flex items-center justify-center gap-2 border-2 px-4 py-2 font-headline text-xs font-bold uppercase tracking-wider shadow-brutal transition-all',
        'hover:translate-x-[1px] hover:translate-y-[1px] hover:shadow-brutal-sm',
        'active:translate-x-[2px] active:translate-y-[2px] active:shadow-none',
        'disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:translate-x-0 disabled:hover:translate-y-0 disabled:hover:shadow-brutal',
        VARIANTS[variant],
        className
      )}
      {...rest}
    >
      {children}
    </button>
  );
}
