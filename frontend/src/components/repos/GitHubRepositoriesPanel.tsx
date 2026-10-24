import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Github, Loader2, Play, RefreshCw } from 'lucide-react';
import { ApiError } from '@/services/apiClient';
import { connectRepository, listRepositories, reindexRepository } from '@/services/platform';
import { cn } from '@/lib/utils';
import type { Repository } from '@/types';

function errorText(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return err instanceof Error ? err.message : fallback;
}

function StatusPill({ status }: { status: Repository['status'] }) {
  const tone =
    status === 'READY'
      ? 'bg-[#d1fae5]'
      : status === 'FAILED'
        ? 'bg-[#ffdad6]'
        : 'bg-[#ffcc00]';
  return (
    <span className={cn('border border-black px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase', tone)}>
      {status === 'CLONING' || status === 'INDEXING' ? (
        <Loader2 className="mr-1 inline h-2.5 w-2.5 animate-spin" />
      ) : null}
      {status}
    </span>
  );
}

export function GitHubRepositoriesPanel() {
  const [repos, setRepos] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [url, setUrl] = useState('');
  const [branch, setBranch] = useState('main');
  const [name, setName] = useState('');

  const load = useCallback(async (silent = false) => {
    if (import.meta.env.MODE === 'test') {
      setLoading(false);
      return;
    }
    if (!silent) setLoading(true);
    try {
      setRepos(await listRepositories());
      setError('');
    } catch (err) {
      setError(errorText(err, 'Could not reach the repository service.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!repos.some((repo) => repo.status === 'CLONING' || repo.status === 'INDEXING')) return;
    const timer = setInterval(() => void load(true), 2500);
    return () => clearInterval(timer);
  }, [repos, load]);

  const connect = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!url.trim()) {
      setError('A GitHub repository URL is required.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const created = await connectRepository({
        url: url.trim(),
        branch: branch.trim() || 'main',
        name: name.trim() || undefined,
      });
      // The backend schedules clone/index in the background; show the pending
      // state immediately so the polling effect starts.
      const optimistic: Repository = { ...created, status: 'CLONING' };
      setRepos((current) => [optimistic, ...current.filter((repo) => repo.id !== created.id)]);
      setUrl('');
      setName('');
      setBranch('main');
      window.setTimeout(() => void load(true), 1500);
    } catch (err) {
      setError(errorText(err, 'Could not register the repository.'));
    } finally {
      setBusy(false);
    }
  };

  const reindex = async (repo: Repository) => {
    setBusy(true);
    setError('');
    try {
      await reindexRepository(repo.id);
      setRepos((current) =>
        current.map((item) => (item.id === repo.id ? { ...item, status: 'CLONING' } : item))
      );
      window.setTimeout(() => void load(true), 1500);
    } catch (err) {
      setError(errorText(err, 'Could not start reindexing.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mt-5 border-2 border-black bg-white shadow-brutal">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b-2 border-black bg-[#f5f0e8] px-4 py-3">
        <div className="flex items-center gap-2">
          <Github className="h-4 w-4 text-black" />
          <h2 className="font-headline text-sm font-bold text-black">GitHub repositories (live)</h2>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          disabled={loading}
          className="flex items-center gap-1 border-2 border-black bg-white px-2 py-1 font-mono text-[10px] font-bold shadow-brutal-sm disabled:opacity-50"
        >
          <RefreshCw className={cn('h-3 w-3', loading && 'animate-spin')} /> Refresh
        </button>
      </div>

      <form onSubmit={(event) => void connect(event)} className="grid gap-3 p-4 md:grid-cols-[1.6fr_0.6fr_0.6fr_auto]">
        <label className="flex flex-col gap-1">
          <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[#555]">
            GitHub URL
          </span>
          <input
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://github.com/owner/repo"
            aria-label="GitHub repository URL"
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[#555]">Branch</span>
          <input
            value={branch}
            onChange={(event) => setBranch(event.target.value)}
            aria-label="Repository branch"
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[#555]">Name (optional)</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="owner/repo"
            aria-label="Repository name"
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          />
        </label>
        <div className="flex items-end">
          <button
            type="submit"
            disabled={busy}
            className="flex h-9 items-center gap-1.5 border-2 border-black bg-[#ffcc00] px-3 font-headline text-xs font-bold text-black shadow-brutal-sm disabled:opacity-50"
          >
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Github className="h-3.5 w-3.5" />}
            Connect &amp; index
          </button>
        </div>
      </form>

      {error && (
        <p className="mx-4 mb-3 flex items-center gap-1.5 border border-[#e63b2e] bg-[#ffdad6] px-2 py-1 font-mono text-[10px] font-bold text-black">
          <AlertTriangle className="h-3 w-3" /> {error}
        </p>
      )}

      <div className="border-t border-black/10 p-4 pt-3">
        {loading ? (
          <p className="font-mono text-[11px] text-[#555]">Loading repositories…</p>
        ) : repos.length === 0 ? (
          <p className="font-mono text-[11px] text-[#555]">
            No GitHub repository is connected yet. Public repositories only; private clones need a
            server-side credential which is intentionally not configured.
          </p>
        ) : (
          <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
            {repos.map((repo) => (
              <article key={repo.id} className="flex flex-col gap-1.5 border-2 border-black bg-white p-3 shadow-brutal-sm">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate font-headline text-sm font-bold text-black">{repo.name}</h3>
                    <p className="truncate font-mono text-[10px] text-[#555]">{repo.url}</p>
                  </div>
                  <StatusPill status={repo.status} />
                </div>
                <p className="font-mono text-[10px] text-[#555]">
                  branch {repo.branch} · commit {repo.commit_sha ? repo.commit_sha.slice(0, 8) : 'not indexed'}
                </p>
                <p className="font-mono text-[10px] text-[#555]">
                  Files {repo.files_indexed} · Symbols {repo.symbols_indexed} · Edges {repo.edges_indexed}
                </p>
                {repo.last_error && (
                  <p className="border border-[#e63b2e] bg-[#ffdad6] px-1.5 py-0.5 font-mono text-[9px] text-black">
                    {repo.last_error}
                  </p>
                )}
                <div className="mt-auto flex items-center justify-between gap-2 pt-1">
                  <span className="inline-flex items-center gap-1 font-mono text-[9px] text-[#555]">
                    {repo.status === 'READY' ? (
                      <CheckCircle2 className="h-3 w-3 text-[#10b981]" />
                    ) : null}
                    {repo.indexed_at ? new Date(repo.indexed_at).toLocaleString() : 'not indexed'}
                  </span>
                  <button
                    type="button"
                    onClick={() => void reindex(repo)}
                    disabled={busy}
                    className="flex items-center gap-1 border border-black bg-white px-1.5 py-0.5 font-mono text-[9px] font-bold hover:bg-[#ffcc00] disabled:opacity-50"
                  >
                    <Play className="h-2.5 w-2.5" /> Reindex
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
