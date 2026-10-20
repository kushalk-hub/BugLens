import { forwardRef } from 'react';
import { cn } from '@/lib/utils';

export type LButtonVariant = 'yellow' | 'white' | 'black' | 'red' | 'ghost';

const variantClasses: Record<LButtonVariant, string> = {
  yellow:
    'bg-[#ffcc00] text-black border-black shadow-brutal hover:bg-[#ffd633] hover:translate-x-[1px] hover:translate-y-[1px] hover:shadow-brutal-sm active:translate-x-[2px] active:translate-y-[2px] active:shadow-none',
  white:
    'bg-white text-black border-black shadow-brutal-sm hover:bg-black/5 active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  black:
    'bg-black text-white border-black shadow-brutal hover:bg-[#333] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  red:
    'bg-[#e63b2e] text-white border-black shadow-brutal-sm hover:opacity-90 active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  ghost:
    'bg-transparent text-black border-transparent hover:border-black hover:bg-black/5 transition-colors',
};

export interface LButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: LButtonVariant;
}

export const LButton = forwardRef<HTMLButtonElement, LButtonProps>(
  ({ variant = 'white', className, type = 'button', ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(
        'inline-flex items-center gap-1.5 border-2 px-3.5 py-2 font-headline text-xs font-bold transition-all cursor-pointer',
        'disabled:cursor-not-allowed disabled:opacity-60',
        variantClasses[variant],
        className
      )}
      {...props}
    />
  )
);
LButton.displayName = 'LButton';
