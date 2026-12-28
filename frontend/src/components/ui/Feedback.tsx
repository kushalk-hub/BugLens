import { useCallback, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { Button } from './Button';
import { ToastContext, type ToastItem } from './toast';
import { cn } from '@/lib/utils';

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn('bl-skeleton rounded-sm', className)} />;
}

export function LoadingState({
  label = 'Loading…',
  rows = 3,
  className,
}: {
  label?: string;
  rows?: number;
  className?: string;
}) {
  return (
    <div role="status" aria-live="polite" className={cn('space-y-2', className)}>
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className={cn('h-10 w-full', i === rows - 1 && 'w-3/4')} />
      ))}
    </div>
  );
}

export function EmptyState({
  icon = 'search_off',
  title,
  body,
  action,
  className,
}: {
  icon?: string;
  title: string;
  body?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('border-2 border-dashed border-border-subtle bg-white p-6 text-center sm:p-8', className)}>
      <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center border-2 border-black bg-accent-yellow-soft">
        <MaterialIcon name={icon} className="text-2xl text-ink" />
      </div>
      <h3 className="font-headline text-base font-bold text-ink">{title}</h3>
      {body && <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-ink-muted">{body}</p>}
      {action && <div className="mt-4 flex flex-wrap items-center justify-center gap-2">{action}</div>}
    </div>
  );
}

export function ErrorState({
  code,
  message,
  details,
  onRetry,
  className,
}: {
  code?: string;
  message: string;
  details?: Array<{ field?: string | null; issue: string }>;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div role="alert" className={cn('border-2 border-[#e8a39d] bg-accent-red-soft p-4 text-ink', className)}>
      <div className="flex flex-wrap items-start gap-3">
        <MaterialIcon name="error" className="text-xl text-accent-red" />
        <div className="min-w-0 flex-1">
          {code && <p className="font-mono text-[11px] font-bold uppercase text-accent-red">{code}</p>}
          <p className="mt-0.5 text-xs font-medium text-ink">{message}</p>
          {details && details.length > 0 && (
            <ul className="mt-2 space-y-1 font-mono text-[11px] text-ink-secondary">
              {details.map((d, i) => (
                <li key={i}>
                  {d.field && <span className="font-bold text-ink">{d.field}: </span>}
                  <span>{d.issue}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        {onRetry && <Button variant="secondary" size="xs" onClick={onRetry}>Retry</Button>}
      </div>
    </div>
  );
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const toast = useCallback((title: string, tone: ToastItem['tone'] = 'info', description?: string) => {
    const id = Date.now() + Math.random();
    setItems((prev) => [...prev.slice(-3), { id, title, tone, description }]);
    window.setTimeout(() => setItems((prev) => prev.filter((t) => t.id !== id)), 4500);
  }, []);
  const value = useMemo(() => ({ toast }), [toast]);
  return (
    <ToastContext.Provider value={value}>
      {children}
      <div aria-live="polite" aria-atomic="false" className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-[calc(100%-2rem)] max-w-sm flex-col gap-2">
        {items.map((item) => (
          <div
            key={item.id}
            className={cn(
              'pointer-events-auto flex items-start gap-2.5 border-2 border-black bg-white p-3 shadow-brutal animate-slide-in',
              item.tone === 'success' && 'border-l-4 border-l-accent-green',
              item.tone === 'error' && 'border-l-4 border-l-accent-red',
              item.tone === 'info' && 'border-l-4 border-l-accent-yellow'
            )}
          >
            <MaterialIcon
              name={item.tone === 'success' ? 'check_circle' : item.tone === 'error' ? 'error' : 'info'}
              className={cn('text-lg', item.tone === 'success' ? 'text-accent-green' : item.tone === 'error' ? 'text-accent-red' : 'text-ink')}
            />
            <div className="min-w-0 flex-1">
              <p className="font-headline text-xs font-bold text-ink">{item.title}</p>
              {item.description && <p className="mt-0.5 text-xs text-ink-muted">{item.description}</p>}
            </div>
            <button type="button" aria-label="Dismiss notification" onClick={() => setItems((prev) => prev.filter((t) => t.id !== item.id))}>
              <MaterialIcon name="close" className="text-base text-ink-muted" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
