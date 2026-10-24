import { AlertTriangle, RefreshCw, WifiOff, ServerCrash } from 'lucide-react';
import type { ApiError } from '@/services/apiClient';
import { cn } from '@/lib/utils';

interface ErrorBannerProps {
  error: ApiError;
  onRetry?: () => void;
  className?: string;
}

const iconMap: Record<string, React.ReactNode> = {
  NETWORK_ERROR: <WifiOff className="w-4 h-4 shrink-0" />,
  INTERNAL_ERROR: <ServerCrash className="w-4 h-4 shrink-0" />,
};

export function ErrorBanner({ error, onRetry, className }: ErrorBannerProps) {
  const icon = iconMap[error.code] ?? <AlertTriangle className="w-4 h-4 shrink-0" />;

  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col gap-2 rounded-lg border border-red-900/50 bg-red-950/30 px-4 py-3 text-sm animate-fade-in',
        className
      )}
    >
      <div className="flex items-start gap-3">
        <span className="text-red-400 mt-0.5">{icon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-mono text-xs text-red-400/80 bg-red-950/50 px-1.5 py-0.5 rounded">
              {error.code}
            </span>
            <span className="text-red-200 font-medium">{error.message}</span>
          </div>
          {error.details.length > 0 && (
            <ul className="mt-2 space-y-1">
              {error.details.map((d, i) => (
                <li key={i} className="text-red-300/80 text-xs">
                  {d.field && <span className="font-mono text-red-400">{d.field}: </span>}
                  {d.issue}
                </li>
              ))}
            </ul>
          )}
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="shrink-0 flex items-center gap-1 text-xs text-red-400 hover:text-red-300 border border-red-900/50 hover:border-red-700/50 px-2 py-1 rounded transition-colors"
          >
            <RefreshCw className="w-3 h-3" />
            Retry
          </button>
        )}
      </div>
    </div>
  );
}
