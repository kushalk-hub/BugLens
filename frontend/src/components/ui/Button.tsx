import { forwardRef } from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cn } from '@/lib/utils';

export type ButtonVariant = 'primary' | 'secondary' | 'dark' | 'danger' | 'ghost' | 'success';
export type ButtonSize = 'xs' | 'sm' | 'md';

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    'bg-[#ffcc00] text-black border-black shadow-brutal hover:bg-[#ffd633] hover:translate-x-[1px] hover:translate-y-[1px] hover:shadow-brutal-sm active:translate-x-[2px] active:translate-y-[2px] active:shadow-none',
  secondary:
    'bg-white text-black border-black shadow-brutal-sm hover:bg-black/5 active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  dark:
    'bg-black text-white border-black shadow-brutal hover:bg-[#333] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  danger:
    'bg-[#b83227] text-white border-[#8f241c] shadow-brutal-sm hover:bg-[#9c2a21] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  success:
    'bg-[#0f7a58] text-white border-[#0b5b43] shadow-brutal-sm hover:bg-[#0c654a] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none',
  ghost:
    'bg-transparent text-black border-transparent hover:border-black hover:bg-black/5',
};

const sizeClasses: Record<ButtonSize, string> = {
  xs: 'px-2.5 py-1 text-[11px]',
  sm: 'px-3 py-1.5 text-xs',
  md: 'px-3.5 py-2 text-xs',
};

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  asChild?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    { variant = 'secondary', size = 'md', loading = false, asChild = false, className, children, disabled, ...props },
    ref
  ) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp
        ref={ref}
        disabled={asChild ? undefined : disabled || loading}
        aria-busy={loading || undefined}
        className={cn(
          'inline-flex items-center justify-center gap-1.5 border-2 font-headline font-bold transition-all cursor-pointer',
          'disabled:cursor-not-allowed disabled:opacity-55 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-black',
          variantClasses[variant],
          sizeClasses[size],
          className
        )}
        {...props}
      >
        {asChild ? (
          children
        ) : (
          <>
            {loading && (
              <span aria-hidden className="inline-block h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" />
            )}
            {children}
          </>
        )}
      </Comp>
    );
  }
);
Button.displayName = 'Button';
