import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';

const LABELS: Record<string, string> = {
  investigations: 'Investigations',
  submit: 'Triage Bug',
  duplicates: 'Duplicate Detection',
  reports: 'Historical Knowledge',
  graph: 'Code Graph',
  'test-verification': 'Fix Verification',
  'crash-testing': 'Crash Testing',
  observability: 'Observability',
  'release-risk': 'Release Risk',
  repositories: 'Repositories',
  integrations: 'Integrations',
  metrics: 'Metrics',
  settings: 'Settings',
};

export function Breadcrumb({ className, trail }: { className?: string; trail?: Array<{ label: string; to?: string }> }) {
  const location = useLocation();
  const segments = location.pathname.split('/').filter(Boolean);
  const items = trail ?? [
    { label: 'Overview', to: '/' },
    ...segments.map((seg, idx) => ({
      label: LABELS[seg] ?? (seg.length === 36 ? `${seg.slice(0, 8)}…` : seg),
      to: idx < segments.length - 1 ? `/${segments.slice(0, idx + 1).join('/')}` : undefined,
    })),
  ];

  return (
    <nav aria-label="Breadcrumb" className={cn('min-w-0', className)}>
      <ol className="flex min-w-0 flex-wrap items-center gap-1.5 text-xs text-ink-muted">
        {items.map((item, i) => (
          <li key={`${item.label}-${i}`} className="flex min-w-0 items-center gap-1.5">
            {i > 0 && <span aria-hidden className="text-border-subtle">/</span>}
            {item.to ? (
              <Link to={item.to} className="truncate hover:text-ink hover:underline">{item.label}</Link>
            ) : (
              <span aria-current="page" className="truncate font-semibold text-ink">{item.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
