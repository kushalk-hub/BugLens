import type { ReactNode } from 'react';

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-lg border border-dashed border-border bg-bg-card px-4 py-10 text-center">
      <h2 className="text-sm font-semibold text-text-primary">{title}</h2>
      <p className="mx-auto mt-1 max-w-md text-xs text-text-muted">{body}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
