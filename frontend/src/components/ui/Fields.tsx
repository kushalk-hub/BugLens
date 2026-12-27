import { forwardRef, useId } from 'react';
import { cn } from '@/lib/utils';

export interface FieldProps {
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  htmlFor?: string;
  className?: string;
  children: React.ReactNode;
}

export function Field({ label, hint, error, required, htmlFor, className, children }: FieldProps) {
  const generatedId = useId();
  const id = htmlFor ?? generatedId;
  return (
    <div className={cn('flex flex-col gap-1.5', className)}>
      <label htmlFor={id} className="bl-label">
        {label}
        {required && <span aria-hidden className="ml-1 text-accent-red">*</span>}
      </label>
      {typeof children === 'function' ? (children as (id: string, describedBy?: string) => React.ReactNode)(id, error || hint ? `${id}-help` : undefined) : children}
      {(error || hint) && (
        <p id={`${id}-help`} className={cn('text-xs leading-relaxed', error ? 'text-accent-red font-medium' : 'text-ink-muted')} role={error ? 'alert' : undefined}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}

export const Input = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input ref={ref} className={cn('bl-input', className)} {...props} />
  )
);
Input.displayName = 'Input';

export const Select = forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, ...props }, ref) => (
    <select ref={ref} className={cn('bl-input cursor-pointer pr-8', className)} {...props} />
  )
);
Select.displayName = 'Select';

export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => (
    <textarea ref={ref} className={cn('bl-input font-mono text-xs leading-relaxed', className)} {...props} />
  )
);
Textarea.displayName = 'Textarea';
