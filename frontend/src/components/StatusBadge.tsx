import type { InvestigationStatus } from '@/types';

const map: Record<string, string> = {
  PENDING: 'bg-slate-500/10 text-slate-300 border-slate-500/30',
  RUNNING: 'bg-blue-500/10 text-blue-300 border-blue-500/30',
  COMPLETED: 'bg-green-500/10 text-green-300 border-green-500/30',
  FAILED: 'bg-red-500/10 text-red-300 border-red-500/30',
  BLOCKED: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
  NEEDS_REVIEW: 'bg-violet-500/10 text-violet-300 border-violet-500/30',
};

export function StatusBadge({ status }: { status: InvestigationStatus | string }) {
  const cls = map[status] || 'bg-slate-500/10 text-slate-300 border-slate-500/30';
  return <span className={`inline-flex items-center rounded border px-2 py-0.5 text-[10px] font-medium ${cls}`}>{String(status).replace('_',' ')}</span>;
}
