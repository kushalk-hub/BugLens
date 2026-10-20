import { AlertTriangle } from 'lucide-react';
import type { ApiError } from '@/services/apiClient';
import { BrutalButton } from './BrutalButton';

export function ErrorPanel({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  return (
    <div role="alert" className="rounded-lg border border-red-900/50 bg-red-950/30 px-4 py-3 text-sm">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-red-950/50 px-1.5 py-0.5 font-mono text-xs text-red-400/80">
              {error.code}
            </span>
            <span className="font-medium text-red-200">{error.message}</span>
          </div>
          {error.details.length > 0 && (
            <ul className="mt-2 space-y-1">
              {error.details.map((d, i) => (
                <li key={i} className="text-xs text-red-300/80">
                  {d.field && <span className="font-mono text-red-400">{d.field}: </span>}
                  {d.issue}
                </li>
              ))}
            </ul>
          )}
        </div>
        {onRetry && (
          <BrutalButton variant="ghost" onClick={onRetry} className="shrink-0 border-red-900/50 text-red-400">
            Retry
          </BrutalButton>
        )}
      </div>
    </div>
  );
}
