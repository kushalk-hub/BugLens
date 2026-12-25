import { useMemo, useState } from 'react';
import { GitBranch, LayoutGrid, List, AlertTriangle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { loadRepos, createRepo, type RepoEntry, type CreateRepoInput } from '@/services/repoStore';
import { NewRepoDialog } from '@/components/repos/NewRepoDialog';
import { RepoCard } from '@/components/repos/RepoCard';
import { LButton } from '@/components/light/LButton';
import { EmptyState } from '@/components/light/Panels';
import { MaterialIcon } from '@/components/light/MaterialIcon';

export function RepositoriesPage() {
  const [repos, setRepos] = useState<RepoEntry[]>(() => loadRepos());
  const [search, setSearch] = useState('');
  const [view, setView] = useState<'grid' | 'list'>('grid');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return repos;
    return repos.filter(
      (r) => r.name.toLowerCase().includes(q) || r.path.toLowerCase().includes(q)
    );
  }, [repos, search]);

  const handleCreate = (input: CreateRepoInput) => {
    try {
      setFormError(null);
      createRepo(input);
      setRepos(loadRepos());
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Could not create repository.');
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-8">
      {/* Header: title + live counter + search + CTA (Stitch code.html:183-229) */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <div>
            <h1 className="font-headline text-2xl font-extrabold tracking-tight text-black">
              Repositories
            </h1>
          </div>
          <div className="inline-flex items-center gap-1.5 border-2 border-black bg-white px-3 py-1 shadow-brutal-sm">
            <span className="h-2.5 w-2.5 animate-pulse rounded-full border border-black bg-[#10b981]" />
            <span className="font-mono text-xs font-bold text-black">
              {filtered.length} {filtered.length === 1 ? 'Active Unit' : 'Active Units'}
            </span>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative w-full sm:w-64">
            <MaterialIcon name="search" className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[18px] text-black" />
            <input
              type="text"
              aria-label="Search repositories"
              placeholder="Search repositories, paths..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full border-2 border-black bg-[#f5f0e8] py-1.5 pl-8 pr-14 font-mono text-xs text-black placeholder:text-[#777] focus:bg-white focus:outline-none focus:shadow-brutal-sm"
            />
            <kbd className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 border border-black bg-white px-1 py-0.2 font-mono text-[10px] text-black">
              ⌘K
            </kbd>
          </div>
          <LButton variant="yellow" onClick={() => setDialogOpen(true)}>
            <MaterialIcon name="add" className="text-[16px] font-bold" />
            + New Repository
          </LButton>
        </div>
      </div>

      <p className="mt-2 font-body text-xs text-[#555]">
        Local catalogue only — selecting a card does not change backend analysis (fixed server
        SAMPLE_REPO_PATH). Card paths are never sent to any endpoint.
      </p>

      {formError && (
        <div className="mt-4 flex items-start gap-2 border-2 border-black bg-white px-3 py-2.5 text-[11px] text-[#e63b2e] shadow-brutal-sm">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{formError}</span>
        </div>
      )}

      {/* Grid / list toggle */}
      <div className="mt-4 flex items-center justify-end gap-1 border-2 border-black bg-white p-1 shadow-brutal-sm" role="group" aria-label="View">
        <button
          type="button"
          aria-label="Grid view"
          aria-pressed={view === 'grid'}
          onClick={() => setView('grid')}
          className={cn('p-1.5 transition-colors', view === 'grid' ? 'bg-black/5' : 'hover:bg-black/5')}
        >
          <LayoutGrid className="h-4 w-4" />
        </button>
        <button
          type="button"
          aria-label="List view"
          aria-pressed={view === 'list'}
          onClick={() => setView('list')}
          className={cn('p-1.5 transition-colors', view === 'list' ? 'bg-black/5' : 'hover:bg-black/5')}
        >
          <List className="h-4 w-4" />
        </button>
      </div>

      {filtered.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            icon="filter_center_focus"
            title={repos.length === 0 ? 'Connect your first repository' : `No repositories match "${search}".`}
            body="Point BugLens to your codebase to index symbols, build AST call graphs, and start automated root-cause investigations. Entries are stored only in this browser."
            action={
              <LButton variant="yellow" onClick={() => setDialogOpen(true)}>
                <MaterialIcon name="add_circle" className="text-[16px]" />
                + New Repository
              </LButton>
            }
          />
        </div>
      ) : view === 'grid' ? (
        <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
          {filtered.map((repo) => (
            <RepoCard key={repo.id} repo={repo} />
          ))}
        </div>
      ) : (
        <div className="mt-6 space-y-2">
          {filtered.map((repo) => (
            <div key={repo.id} className="flex items-center gap-3 border-2 border-black bg-white p-4 shadow-brutal-sm">
              <GitBranch className="h-4 w-4 shrink-0" />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="truncate font-mono text-sm font-bold text-black">{repo.name}</span>
                  {repo.synthetic && (
                    <span className="border border-black bg-[#ffcc00] px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase text-black">
                      Synthetic
                    </span>
                  )}
                </div>
                <div className="truncate font-mono text-[11px] text-[#555]">{repo.path}</div>
              </div>
              <span className="shrink-0 font-mono text-xs text-[#555]">{repo.language}</span>
            </div>
          ))}
        </div>
      )}

      <NewRepoDialog open={dialogOpen} onOpenChange={setDialogOpen} onCreate={handleCreate} />
    </div>
  );
}
