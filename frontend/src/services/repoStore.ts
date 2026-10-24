export const STORAGE_KEY = 'buglens.repos.v1';

export interface RepoEntry {
  id: string;
  name: string;
  path: string;
  description: string;
  language: string;
  synthetic: boolean;
  createdAt: string;
}

export interface CreateRepoInput {
  name: string;
  path: string;
  description?: string;
  language?: string;
}

const NAME_MAX = 100;
const PATH_MAX = 500;
const DESC_MAX = 2000;

function newId(): string {
  try {
    return crypto.randomUUID();
  } catch {
    return `repo-${Date.now()}-${Math.floor(Math.random() * 1e9)}`;
  }
}

function isRepoEntry(value: unknown): value is RepoEntry {
  if (typeof value !== 'object' || value === null) return false;
  const v = value as Record<string, unknown>;
  return typeof v.id === 'string' && typeof v.name === 'string' && typeof v.path === 'string';
}

function readRaw(): RepoEntry[] | null {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === null) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isRepoEntry);
  } catch {
    return [];
  }
}

export function loadRepos(): RepoEntry[] {
  const existing = readRaw();
  if (existing !== null) {
    // Remove the old walkthrough-only entry from existing browser storage.
    const realRepos = existing.filter((repo) => repo.name !== 'BugLens demo corpus (demo)');
    if (realRepos.length !== existing.length) saveRepos(realRepos);
    return realRepos;
  }
  saveRepos([]);
  return [];
}

export function saveRepos(repos: RepoEntry[]): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(repos));
  } catch {
    // storage unavailable: creation still succeeds in-memory for the session
  }
}

export function clearRepos(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // storage unavailable: creation still succeeds in-memory for the session
  }
}

export function createRepo(input: CreateRepoInput): RepoEntry {
  const name = (input.name ?? '').trim();
  const path = (input.path ?? '').trim();
  const description = (input.description ?? '').trim();
  if (!name) throw new Error('Name is required.');
  if (!path) throw new Error('Path is required.');
  if (name.length > NAME_MAX) throw new Error(`Name must be ≤ ${NAME_MAX} characters.`);
  if (path.length > PATH_MAX) throw new Error(`Path must be ≤ ${PATH_MAX} characters.`);
  if (description.length > DESC_MAX) throw new Error(`Description must be ≤ ${DESC_MAX} characters.`);

  const entry: RepoEntry = {
    id: newId(),
    name,
    path,
    description,
    language: (input.language ?? 'Other').trim() || 'Other',
    synthetic: false,
    createdAt: new Date().toISOString(),
  };
  const current = loadRepos();
  saveRepos([entry, ...current]);
  return entry;
}
