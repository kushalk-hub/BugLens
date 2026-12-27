import { useMemo, useState } from 'react';
import { GitBranch, LayoutGrid, List } from 'lucide-react';
import { cn } from '@/lib/utils';
import { loadRepos, createRepo, type RepoEntry, type CreateRepoInput } from '@/services/repoStore';
import { NewRepoDialog } from '@/components/repos/NewRepoDialog';
import { RepoCard } from '@/components/repos/RepoCard';
import { LButton } from '@/components/light/LButton';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import {
  Badge,
  Button,
  Card,
  CardContent,
  EmptyState,
  ErrorState,
  Field,
  Input,
  SectionHeading,
} from '@/components/ui';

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
    <div className="mx-auto w-full max-w-7xl flex-1 p-5 md:p-8">
      <div className="flex flex-col gap-4 border-b border-border-subtle pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="bl-label">BugLens / Workspace</p>
          <h1 className="mt-1 font-headline text-2xl font-extrabold tracking-tight text-ink">
            Repositories
          </h1>
          <p className="mt-1 text-xs text-ink-muted">
            Local catalogue of repository paths saved in this browser.
          </p>
        </div>
        <LButton variant="yellow" onClick={() => setDialogOpen(true)}>
          <MaterialIcon name="add" className="text-[16px] font-bold" />
          + New Repository
        </LButton>
      </div>

      <Card className="mt-5">
        <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-2 text-xs text-ink-secondary">
            <MaterialIcon name="info" className="mt-0.5 text-base text-ink" />
            <p>
              <span className="font-bold text-ink">Local catalogue only</span> — selecting a card does
              not change backend analysis (fixed server SAMPLE_REPO_PATH). Card paths are never sent
              to any endpoint.
            </p>
          </div>
          <Badge tone="neutral" className="shrink-0 self-start sm:self-center">
            {repos.length} saved {repos.length === 1 ? 'entry' : 'entries'}
          </Badge>
        </CardContent>
      </Card>

      {formError && (
        <div className="mt-4">
          <ErrorState code="Catalogue error" message={formError} />
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-end justify-between gap-3">
        <Field label="Search repositories" className="w-full sm:w-72" htmlFor="repo-search">
          <div className="relative">
            <MaterialIcon
              name="search"
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[18px] text-ink-muted"
            />
            <Input
              id="repo-search"
              type="text"
              placeholder="Name or local path..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8 font-mono text-xs"
            />
          </div>
        </Field>
        <div className="flex items-center gap-2">
          <span className="bl-label">View</span>
          <div className="inline-flex border border-border-subtle bg-white p-0.5 shadow-soft" role="group" aria-label="View">
            <button
              type="button"
              aria-label="Grid view"
              aria-pressed={view === 'grid'}
              onClick={() => setView('grid')}
              className={cn(
                'p-1.5 text-ink-muted transition-colors hover:text-ink',
                view === 'grid' && 'bg-accent-yellow-soft text-ink'
              )}
            >
              <LayoutGrid className="h-4 w-4" />
            </button>
            <button
              type="button"
              aria-label="List view"
              aria-pressed={view === 'list'}
              onClick={() => setView('list')}
              className={cn(
                'p-1.5 text-ink-muted transition-colors hover:text-ink',
                view === 'list' && 'bg-accent-yellow-soft text-ink'
              )}
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      <div className="mt-6">
        <SectionHeading
          title="Catalogue"
          count={filtered.length}
          description="Entries are stored only in this browser; no indexing status is reported."
        />

        {filtered.length === 0 ? (
          <EmptyState
            icon="filter_center_focus"
            title={repos.length === 0 ? 'Connect your first repository' : `No repositories match "${search}".`}
            body={
              repos.length === 0
                ? 'Add a repository name and local path to your browser catalogue. Entries are local bookmarks only and are not sent to the backend.'
                : 'Try a different name or path search.'
            }
            action={
              repos.length === 0 ? (
                <LButton variant="yellow" onClick={() => setDialogOpen(true)}>
                  <MaterialIcon name="add_circle" className="text-[16px]" />
                  + New Repository
                </LButton>
              ) : (
                <Button variant="secondary" size="sm" onClick={() => setSearch('')}>
                  Clear search
                </Button>
              )
            }
          />
        ) : view === 'grid' ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {filtered.map((repo) => (
              <RepoCard key={repo.id} repo={repo} />
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            {filtered.map((repo) => (
              <Card key={repo.id}>
                <CardContent className="flex items-center gap-3 py-3.5">
                  <GitBranch className="h-4 w-4 shrink-0 text-ink-muted" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate font-headline text-sm font-bold text-ink">{repo.name}</div>
                    <div className="truncate font-mono text-[11px] text-ink-muted">{repo.path}</div>
                  </div>
                  <span className="shrink-0 font-mono text-xs text-ink-muted">{repo.language}</span>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      <NewRepoDialog open={dialogOpen} onOpenChange={setDialogOpen} onCreate={handleCreate} />
    </div>
  );
}
