import { useState } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { LButton } from '@/components/light/LButton';
import type { CreateRepoInput } from '@/services/repoStore';

interface NewRepoDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreate: (input: CreateRepoInput) => void;
}

const LANGUAGES = ['Python', 'TypeScript', 'JavaScript', 'Go', 'Rust', 'Java', 'Other'];

const inputClass =
  'w-full border-2 border-black bg-[#f5f0e8] px-3 py-2 font-mono text-xs text-black placeholder:text-[#777] focus:bg-white focus:outline-none focus:shadow-brutal-sm transition-all';

export function NewRepoDialog({ open, onOpenChange, onCreate }: NewRepoDialogProps) {
  const [name, setName] = useState('');
  const [path, setPath] = useState('');
  const [description, setDescription] = useState('');
  const [language, setLanguage] = useState('Python');
  const [errors, setErrors] = useState<{ name?: string; path?: string; description?: string }>({});

  const reset = () => {
    setName('');
    setPath('');
    setDescription('');
    setLanguage('Python');
    setErrors({});
  };

  const handleCreate = () => {
    const next: typeof errors = {};
    if (!name.trim()) next.name = 'Name is required.';
    else if (name.trim().length > 100) next.name = 'Name must be ≤ 100 characters.';
    if (!path.trim()) next.path = 'Path is required.';
    else if (path.trim().length > 500) next.path = 'Path must be ≤ 500 characters.';
    if (description.trim().length > 2000) next.description = 'Description must be ≤ 2000 characters.';
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    onCreate({ name: name.trim(), path: path.trim(), description: description.trim(), language });
    reset();
    onOpenChange(false);
  };

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(v) => {
        if (!v) reset();
        onOpenChange(v);
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60" />
        <Dialog.Content
          aria-describedby="repo-dialog-subtitle"
          aria-labelledby="repo-dialog-title"
          className="fixed left-1/2 top-1/2 z-50 flex max-h-[90vh] w-[calc(100vw-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 flex-col gap-4 overflow-y-auto border-2 border-black bg-white p-6 shadow-brutal-xl"
        >
          <div className="flex items-start justify-between border-b-2 border-black pb-3">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center border-2 border-black bg-[#ffcc00] shadow-brutal-sm">
                <MaterialIcon name="add_link" className="text-[20px] font-bold text-black" />
              </div>
              <div>
                <Dialog.Title id="repo-dialog-title" className="font-headline text-lg font-extrabold tracking-tight text-black">
                  + Connect Repository
                </Dialog.Title>
                <p id="repo-dialog-subtitle" className="font-mono text-xs text-[#555]">
                  Local catalogue only — never sent to the backend.
                </p>
              </div>
            </div>
            <Dialog.Close
              aria-label="Close"
              className="border-2 border-black p-1 shadow-brutal-sm transition-all hover:bg-black/10 active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
            >
              <MaterialIcon name="close" className="text-[18px]" />
            </Dialog.Close>
          </div>

          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-1">
              <label htmlFor="repo-name" className="flex items-center justify-between font-headline text-xs font-bold text-black">
                <span>Repository Name <span className="text-[#e63b2e]">*</span></span>
                <span className="font-mono text-[10px] font-normal text-[#666]">Unique ID</span>
              </label>
              <input
                id="repo-name"
                aria-label="Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. backend-api"
                className={inputClass}
              />
              {errors.name && <p className="font-mono text-xs font-bold text-[#e63b2e]">{errors.name}</p>}
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="repo-path" className="flex items-center justify-between font-headline text-xs font-bold text-black">
                <span>Repository Path <span className="text-[#e63b2e]">*</span></span>
                <span className="font-mono text-[10px] font-normal text-[#666]">Local host path</span>
              </label>
              <input
                id="repo-path"
                aria-label="Path"
                value={path}
                onChange={(e) => setPath(e.target.value)}
                placeholder="e.g. ./sample_repo or /workspace/src"
                className={inputClass}
              />
              {errors.path && <p className="font-mono text-xs font-bold text-[#e63b2e]">{errors.path}</p>}
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="repo-desc" className="flex items-center justify-between font-headline text-xs font-bold text-black">
                <span>Description</span>
                <span className="font-mono text-[10px] font-normal text-[#666]">Optional AI context</span>
              </label>
              <textarea
                id="repo-desc"
                aria-label="Description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={2}
                placeholder="Context for this catalogue entry"
                className={`${inputClass} resize-none`}
              />
              {errors.description && <p className="font-mono text-xs font-bold text-[#e63b2e]">{errors.description}</p>}
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="repo-lang" className="font-headline text-xs font-bold text-black">
                Primary Language
              </label>
              <select
                id="repo-lang"
                aria-label="Language"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className={`${inputClass} cursor-pointer appearance-none pr-8`}
              >
                {LANGUAGES.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="mt-1 flex items-center justify-end gap-3 border-t-2 border-black pt-4">
            <Dialog.Close asChild>
              <LButton variant="white">Cancel</LButton>
            </Dialog.Close>
            <LButton variant="yellow" onClick={handleCreate}>
              <MaterialIcon name="check" className="text-[16px] font-bold" />
              Create Repository
            </LButton>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
