import { GitBranch, RefreshCw, FileCode2, Clock, CheckCircle2, AlertCircle, Plus, Loader2, AlertTriangle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface Repository {
  id: string;
  name: string;
  url: string;
  indexed_files: number;
  total_files: number;
  status: 'indexed' | 'indexing' | 'error' | 'pending';
  last_sync: string;
  error?: string;
  language: string;
}

const DEMO_REPOS: Repository[] = [
  { id: 'r1', name: 'shop/pricing', url: 'https://github.com/example/shop', indexed_files: 1248, total_files: 1248, status: 'indexed', last_sync: '2026-10-14T18:02:00Z', language: 'Python' },
  { id: 'r2', name: 'auth-service', url: 'https://github.com/example/auth-service', indexed_files: 892, total_files: 892, status: 'indexed', last_sync: '2026-10-14T17:45:00Z', language: 'Python' },
  { id: 'r3', name: 'order-processor', url: 'https://github.com/example/order-processor', indexed_files: 1840, total_files: 3102, status: 'indexing', last_sync: '2026-10-14T20:30:00Z', language: 'Python' },
  { id: 'r4', name: 'ws-gateway', url: 'https://github.com/example/ws-gateway', indexed_files: 0, total_files: 512, status: 'error', last_sync: '2026-10-13T10:00:00Z', error: 'Authentication failed: invalid deploy key', language: 'TypeScript' },
  { id: 'r5', name: 'tax-engine', url: 'https://github.com/example/tax-engine', indexed_files: 0, total_files: 0, status: 'pending', last_sync: '—', language: 'Python' },
];

const statusConfig = {
  indexed: { icon: <CheckCircle2 className="w-3.5 h-3.5" />, color: 'text-accent-green', label: 'Indexed' },
  indexing: { icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />, color: 'text-status-running', label: 'Indexing' },
  error: { icon: <AlertCircle className="w-3.5 h-3.5" />, color: 'text-status-failed', label: 'Error' },
  pending: { icon: <Clock className="w-3.5 h-3.5" />, color: 'text-text-muted', label: 'Pending' },
};

function RepoCard({ repo }: { repo: Repository }) {
  const status = statusConfig[repo.status];
  const progress = repo.total_files > 0 ? (repo.indexed_files / repo.total_files) * 100 : 0;

  return (
    <div className={cn(
      'rounded-lg border bg-bg-card p-4 space-y-3 hover:border-border-bright/20 transition-colors',
      repo.status === 'error' ? 'border-red-900/40' : 'border-border'
    )}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <GitBranch className="w-3.5 h-3.5 text-text-muted shrink-0" />
            <span className="font-mono text-sm font-medium text-text-primary truncate">{repo.name}</span>
          </div>
          <a href={repo.url} target="_blank" rel="noopener noreferrer"
            className="text-[10px] text-text-muted hover:text-accent-green transition-colors truncate block max-w-xs">
            {repo.url}
          </a>
        </div>
        <div className={cn('flex items-center gap-1.5 shrink-0 text-xs font-medium', status.color)}>
          {status.icon}
          {status.label}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-2 text-xs">
        <div>
          <div className="text-text-muted text-[10px]">Files indexed</div>
          <div className="font-mono text-text-primary">
            {repo.indexed_files.toLocaleString()}
            {repo.total_files > 0 && <span className="text-text-muted">/{repo.total_files.toLocaleString()}</span>}
          </div>
        </div>
        <div>
          <div className="text-text-muted text-[10px]">Language</div>
          <div className="text-text-primary">{repo.language}</div>
        </div>
        <div>
          <div className="text-text-muted text-[10px]">Last sync</div>
          <div className="text-text-primary text-[10px]">
            {repo.last_sync === '—' ? '—' : new Date(repo.last_sync).toLocaleTimeString()}
          </div>
        </div>
      </div>

      {/* Progress */}
      {repo.status === 'indexing' && (
        <div className="space-y-1">
          <div className="h-1.5 rounded-full bg-border overflow-hidden">
            <div className="h-full rounded-full bg-status-running animate-pulse" style={{ width: `${progress}%` }} />
          </div>
          <p className="text-[10px] text-text-muted">{Math.round(progress)}% complete</p>
        </div>
      )}

      {/* Error */}
      {repo.error && (
        <div className="flex items-start gap-2 rounded border border-red-900/40 bg-red-950/20 p-2 text-[10px] text-red-300">
          <AlertCircle className="w-3 h-3 mt-0.5 shrink-0 text-red-400" />
          {repo.error}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-2 pt-1">
        <button className="flex items-center gap-1 text-[10px] text-text-muted hover:text-accent-green border border-border hover:border-accent-green/30 px-2 py-1 rounded transition-colors">
          <RefreshCw className="w-3 h-3" />
          Re-index
        </button>
        <button className="flex items-center gap-1 text-[10px] text-text-muted hover:text-text-primary border border-border hover:border-border-bright/30 px-2 py-1 rounded transition-colors">
          <FileCode2 className="w-3 h-3" />
          Browse files
        </button>
      </div>
    </div>
  );
}

export function RepositoriesPage() {
  return (
    <div className="p-6 max-w-5xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2">
            <GitBranch className="w-5 h-5 text-accent-green" />
            Repositories
          </h1>
          <p className="text-xs text-text-muted mt-0.5">Repository inventory and indexing are not available from the current API.</p>
        </div>
        <button className="flex items-center gap-2 rounded-lg bg-accent-green px-4 py-2 text-sm font-semibold text-bg-base hover:bg-accent-green-dim shadow-glow-green-sm transition-all">
          <Plus className="w-4 h-4" />
          Connect Repository
        </button>
      </div>

      <div className="flex items-start gap-2 rounded-md border border-amber-800/40 bg-amber-950/20 px-3 py-2.5 text-[11px] text-amber-300"><AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0"/><span>Preview only: the repository cards below are illustrative sample data. Connect, re-index, and browse actions are not wired to backend endpoints.</span></div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {DEMO_REPOS.map((repo) => <RepoCard key={repo.id} repo={repo} />)}
      </div>
    </div>
  );
}
