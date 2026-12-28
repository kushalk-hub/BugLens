import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/utils';

export function Card({ className, strong = false, children }: { className?: string; strong?: boolean; children: ReactNode }) {
  return <section className={cn(strong ? 'bl-panel-strong' : 'bl-panel', className)}>{children}</section>;
}

export function CardHeader({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn('flex flex-wrap items-start justify-between gap-3 border-b border-border-subtle px-4 py-3 sm:px-5', className)}>{children}</div>;
}

export function CardTitle({ title, subtitle, className }: { title: ReactNode; subtitle?: ReactNode; className?: string }) {
  return (
    <div className={cn('min-w-0', className)}>
      <h2 className="font-headline text-sm font-bold tracking-tight text-ink">{title}</h2>
      {subtitle && <p className="mt-0.5 text-xs text-ink-muted">{subtitle}</p>}
    </div>
  );
}

export function CardContent({ className, children, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('p-4 sm:p-5', className)} {...props}>{children}</div>;
}

export function CardFooter({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn('flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle bg-bg-elevated/40 px-4 py-2.5 text-xs sm:px-5', className)}>{children}</div>;
}

export function SectionHeading({
  title,
  count,
  description,
  actions,
}: {
  title: string;
  count?: number | string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
      <div className="min-w-0">
        <h2 className="font-headline text-sm font-bold uppercase tracking-wider text-ink">
          {title}
          {count !== undefined && (
            <span className="ml-2 border border-border-subtle bg-white px-1.5 py-0.5 font-mono text-[11px] text-ink-muted">{count}</span>
          )}
        </h2>
        {description && <p className="mt-1 text-xs text-ink-muted">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function MetricCard({
  label,
  value,
  hint,
  tone = 'neutral',
  className,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: 'neutral' | 'accent' | 'success' | 'danger' | 'warning';
  className?: string;
}) {
  const bar = {
    neutral: 'bg-ink',
    accent: 'bg-accent-yellow',
    success: 'bg-accent-green',
    danger: 'bg-accent-red',
    warning: 'bg-[#a36b00]',
  }[tone];
  return (
    <Card className={cn('relative overflow-hidden', className)}>
      <div className={cn('h-1 w-full', bar)} aria-hidden />
      <div className="px-4 py-3.5 sm:px-5">
        <p className="bl-label">{label}</p>
        <p className="mt-2 font-headline text-2xl font-extrabold leading-none tracking-tight text-ink tabular-nums">{value}</p>
        {hint && <p className="mt-2 text-xs text-ink-muted">{hint}</p>}
      </div>
    </Card>
  );
}
