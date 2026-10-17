import type { ReactNode } from 'react';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { LButton } from '@/components/light/LButton';

export interface PageHeaderProps {
  title: string;
  eyebrow?: string;
  actions?: ReactNode;
}

/** Light-system page header: eyebrow + display title + right-aligned actions. */
export function PageHeader({ title, eyebrow, actions }: PageHeaderProps) {
  return (
    <header className="flex flex-col gap-3 border-b-2 border-black pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {eyebrow && (
          <p className="font-mono text-xs uppercase tracking-widest text-[#4a4a4a]">{eyebrow}</p>
        )}
        <h1 className="font-headline text-3xl font-bold tracking-tight text-black">{title}</h1>
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  );
}

export interface LoadingPanelProps {
  message?: string;
}

/** Indeterminate loading panel with an honest, caller-supplied message. */
export function LoadingPanel({ message = 'Loading…' }: LoadingPanelProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="mt-6 flex items-center gap-3 border-2 border-black bg-white p-6 shadow-brutal-sm"
    >
      <span
        className="h-4 w-4 animate-spin rounded-full border-2 border-black border-t-transparent"
        aria-hidden="true"
      />
      <span className="font-body text-sm text-[#4a4a4a]">{message}</span>
    </div>
  );
}

export interface ErrorPanelProps {
  code: string;
  message: string;
  onRetry?: () => void;
}

/** Light-system error surface. Shows the raw backend code, never invents one. */
export function ErrorPanel({ code, message, onRetry }: ErrorPanelProps) {
  return (
    <div
      role="alert"
      className="flex flex-col gap-3 border-2 border-black bg-[#ffe5e5] p-5 shadow-brutal-sm sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <MaterialIcon name="error" className="text-xl text-[#b91c1c]" />
        <div className="min-w-0">
          <p className="font-mono text-xs font-bold uppercase tracking-wide text-[#b91c1c]">{code}</p>
          <p className="font-body text-sm text-black">{message}</p>
        </div>
      </div>
      {onRetry && (
        <LButton variant="white" onClick={onRetry} className="shrink-0">
          <MaterialIcon name="refresh" /> Retry
        </LButton>
      )}
    </div>
  );
}

export interface EmptyStateProps {
  icon?: string;
  title: string;
  body?: string;
  action?: ReactNode;
}

/** Light-system empty state: dashed frame, icon, honest copy, optional CTA. */
export function EmptyState({ icon = 'inbox', title, body, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center gap-3 border-2 border-dashed border-black bg-white p-10 text-center">
      <MaterialIcon name={icon} className="text-4xl text-[#4a4a4a]" />
      <h2 className="font-headline text-lg font-bold text-black">{title}</h2>
      {body && <p className="max-w-md font-body text-sm text-[#4a4a4a]">{body}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}
