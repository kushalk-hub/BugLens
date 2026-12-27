import type { ReactNode } from 'react';
import { MaterialIcon } from './MaterialIcon';
import { cn } from '@/lib/utils';

export function PageHeader({
  title,
  eyebrow,
  actions,
  className,
}: {
  title: string;
  eyebrow?: string;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn('flex flex-col gap-3 border-b border-border-subtle bg-white px-4 py-4 sm:px-8 md:flex-row md:items-center md:justify-between', className)}>
      <div className="min-w-0">
        {eyebrow && (
          <p className="bl-label">{eyebrow}</p>
        )}
        <h1 className="font-headline text-xl font-extrabold tracking-tight text-ink sm:text-2xl">{title}</h1>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function EmptyState({
  icon,
  title,
  body,
  action,
  className,
}: {
  icon: string;
  title: string;
  body: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('border-2 border-dashed border-border-subtle bg-white p-6 text-center shadow-soft sm:p-8', className)}>
      <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center border-2 border-black bg-accent-yellow-soft">
        <MaterialIcon name={icon} className="text-2xl text-ink" />
      </div>
      <h3 className="font-headline text-lg font-extrabold tracking-tight text-ink">{title}</h3>
      <p className="mx-auto mb-5 mt-1.5 max-w-md font-body text-xs leading-relaxed text-ink-muted">{body}</p>
      {action}
    </div>
  );
}

export function ErrorPanel({ code, message, onRetry }: { code: string; message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="border-2 border-[#e8a39d] bg-accent-red-soft p-4 shadow-soft">
      <div className="flex flex-wrap items-start gap-2">
        <MaterialIcon name="error" className="text-xl text-accent-red" />
        <div className="min-w-0 flex-1">
          <p className="font-mono text-xs font-bold uppercase text-accent-red">{code}</p>
          <p className="mt-0.5 font-body text-sm text-ink">{message}</p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="shrink-0 border-2 border-black bg-white px-2.5 py-1 font-headline text-xs font-bold shadow-brutal-sm transition-all hover:bg-bg-elevated active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
          >
            Retry
          </button>
        )}
      </div>
    </div>
  );
}

export function LoadingPanel({ message }: { message: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-2 border border-border-subtle bg-white px-4 py-10 font-body text-sm text-ink-muted shadow-soft">
      <span aria-hidden className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-ink border-t-transparent" />
      {message}
    </div>
  );
}
