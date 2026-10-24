import { useMemo, useState, type FormEvent } from 'react';
import { PageHeader, EmptyState } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { RepoCard } from '@/components/repos/RepoCard';
import { GitHubRepositoriesPanel } from '@/components/repos/GitHubRepositoriesPanel';
import { createRepo, loadRepos, type RepoEntry } from '@/services/repoStore';

interface FieldErrors {
  name?: string;
  path?: string;
}

function Field({
  id,
  label,
  value,
  onChange,
  error,
  placeholder,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  error?: string;
  placeholder?: string;
}) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="font-mono text-[11px] font-bold uppercase tracking-wider text-black">
        {label}
      </label>
      <input
        id={id}
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        className="border-2 border-black bg-white px-3 py-2 font-body text-sm text-black placeholder:text-[#999] focus:outline-none focus-visible:bg-[#f5f0e8]"
      />
      {error && <span className="font-body text-xs font-semibold text-[#e63b2e]">{error}</span>}
    </div>
  );
}

function NewRepositoryDialog({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated: (repo: RepoEntry) => void;
}) {
  const [name, setName] = useState('');
  const [path, setPath] = useState('');
  const [description, setDescription] = useState('');
  const [language, setLanguage] = useState('Python');
  const [errors, setErrors] = useState<FieldErrors>({});

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const next: FieldErrors = {};
    if (!name.trim()) next.name = 'Name is required.';
    if (!path.trim()) next.path = 'Path is required.';
    if (next.name || next.path) {
      setErrors(next);
      return;
    }
    try {
      const created = createRepo({ name, path, description, language });
      onCreated(created);
    } catch (err: unknown) {
      setErrors({ name: err instanceof Error ? err.message : 'Could not create repository.' });
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/60 p-4">
      <div role="dialog" aria-label="New repository" className="w-full max-w-lg border-2 border-black bg-white shadow-brutal">
        <div className="flex items-center justify-between border-b-2 border-black bg-[#f5f0e8] px-5 py-3">
          <h2 className="font-headline text-lg font-bold text-black">New repository</h2>
          <button type="button" onClick={onClose} aria-label="Close dialog" className="hover:opacity-70">
            <MaterialIcon name="close" className="text-[20px] text-black" />
          </button>
        </div>
        <form onSubmit={submit} className="flex flex-col gap-4 p-5">
          <Field id="repo-name" label="Name" value={name} onChange={setName} error={errors.name} placeholder="my-repo" />
          <Field id="repo-path" label="Path" value={path} onChange={setPath} error={errors.path} placeholder="/path/to/repo" />
          <Field id="repo-language" label="Language" value={language} onChange={setLanguage} placeholder="Python" />
          <div className="flex flex-col gap-1">
            <label htmlFor="repo-description" className="font-mono text-[11px] font-bold uppercase tracking-wider text-black">
              Description
            </label>
            <textarea
              id="repo-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={3}
              className="border-2 border-black bg-white px-3 py-2 font-body text-sm text-black placeholder:text-[#999] focus:outline-none focus-visible:bg-[#f5f0e8]"
            />
          </div>
          <div className="flex justify-end gap-2 border-t-2 border-black pt-4">
            <LButton variant="white" onClick={onClose}>
              Cancel
            </LButton>
            <LButton variant="yellow" type="submit">
              Create repository
            </LButton>
          </div>
        </form>
      </div>
    </div>
  );
}

export function RepositoriesPage() {
  const [repos, setRepos] = useState<RepoEntry[]>(() => loadRepos());
  const [query, setQuery] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return repos;
    return repos.filter(
      (repo) => repo.name.toLowerCase().includes(q) || repo.path.toLowerCase().includes(q)
    );
  }, [repos, query]);

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-8">
      <PageHeader
        title="Repositories"
        eyebrow="BugLens / Repositories"
        actions={
          <LButton variant="yellow" onClick={() => setDialogOpen(true)}>
            <MaterialIcon name="add" className="text-base" /> New repository
          </LButton>
        }
      />

      <p className="mt-4 font-body text-sm text-[#4a4a4a]">
        Connect a public GitHub repository to clone it, index its Python code graph and make it
        available to investigations. The local path catalogue below is stored only in this browser.
      </p>

      <GitHubRepositoriesPanel />

      <h2 className="mt-8 font-headline text-lg font-bold text-black">Local path catalogue</h2>
      <p className="mt-1 font-body text-sm text-[#4a4a4a]">
        This is a local catalogue only — repository paths are stored in your browser and never sent
        to the backend.
      </p>

      <div className="mt-4 flex items-center gap-2 border-2 border-black bg-white px-3 py-2 shadow-brutal-sm">
        <MaterialIcon name="search" className="text-[20px] text-[#555]" />
        <input
          type="text"
          aria-label="Search repositories"
          placeholder="Search by name or path…"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          className="w-full bg-transparent font-body text-sm text-black placeholder:text-[#999] focus:outline-none"
        />
      </div>

      {filtered.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            icon="folder_off"
            title={`No repositories match “${query.trim()}”`}
            body="Clear the search or add a new repository to the catalogue."
          />
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map((repo) => (
            <RepoCard key={repo.id} repo={repo} />
          ))}
        </div>
      )}

      {dialogOpen && (
        <NewRepositoryDialog
          onClose={() => setDialogOpen(false)}
          onCreated={(repo) => {
            setRepos((current) => [repo, ...current]);
            setDialogOpen(false);
          }}
        />
      )}
    </div>
  );
}
