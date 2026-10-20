import type { ReactNode } from 'react';
import { MaterialIcon } from './MaterialIcon';

export function PageHeader({
  title,
  eyebrow,
  actions,
}: {
  title: string;
  eyebrow?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="sticky top-0 z-20 flex flex-col gap-4 border-b-2 border-black bg-white px-8 py-4 md:flex-row md:items-center md:justify-between">
      <div className="flex flex-wrap items-center gap-4">
        <div>
          {eyebrow && (
            <p className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#555]">{eyebrow}</p>
          )}
          <h1 className="font-headline text-2xl font-extrabold tracking-tight text-black">{title}</h1>
        </div>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </header>
  );
}

export function EmptyState({
  icon,
  title,
  body,
  action,
}: {
  icon: string;
  title: string;
  body: string;
  action?: ReactNode;
}) {
  return (
    <div className="border-2 border-dashed border-black bg-white p-8 text-center shadow-brutal">
      <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center border-2 border-black bg-[#ffcc00] shadow-brutal">
        <MaterialIcon name={icon} className="text-[32px] text-black" />
      </div>
      <h4 className="font-headline text-xl font-extrabold tracking-tight text-black">{title}</h4>
      <p className="mx-auto mb-6 mt-2 max-w-md font-body text-xs leading-relaxed text-[#4a4a4a]">{body}</p>
      {action}
    </div>
  );
}

export function ErrorPanel({ code, message, onRetry }: { code: string; message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="border-2 border-black bg-white p-4 shadow-brutal">
      <div className="flex items-start gap-2">
        <MaterialIcon name="error" className="text-[#e63b2e]" />
        <div className="min-w-0 flex-1">
          <p className="font-mono text-xs font-bold text-black">{code}</p>
          <p className="mt-0.5 font-body text-sm text-black">{message}</p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="shrink-0 border-2 border-black bg-white px-2 py-1 font-headline text-xs font-bold shadow-brutal-sm transition-all active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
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
    <div className="flex items-center justify-center gap-2 border-2 border-black bg-white px-4 py-10 font-body text-sm text-black shadow-brutal-sm">
      <span aria-hidden className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-black border-t-transparent" />
      {message}
    </div>
  );
}
