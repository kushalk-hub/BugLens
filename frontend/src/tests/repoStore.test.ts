import { describe, it, expect, beforeEach } from 'vitest';
import { loadRepos, saveRepos, createRepo, STORAGE_KEY, type RepoEntry } from '@/services/repoStore';

beforeEach(() => {
  window.localStorage.clear();
});

describe('repoStore', () => {
  it('seeds exactly one clearly-labelled synthetic demo entry when empty', () => {
    const repos = loadRepos();
    expect(repos.length).toBe(1);
    expect(repos.every((r) => r.synthetic)).toBe(true);
    expect(repos[0].name).toContain('demo corpus');
  });

  it('does not overwrite existing data on second load', () => {
    const first = loadRepos();
    expect(loadRepos()).toEqual(first);
  });

  it('survives corrupt JSON with empty state', () => {
    window.localStorage.setItem(STORAGE_KEY, '{bad json');
    expect(loadRepos()).toEqual([]);
  });

  it('validates required name and path and field limits', () => {
    expect(() => createRepo({ name: '', path: '/x' })).toThrow(/name/i);
    expect(() => createRepo({ name: 'ok', path: '' })).toThrow(/path/i);
    expect(() => createRepo({ name: 'a'.repeat(101), path: '/x' })).toThrow();
    expect(() => createRepo({ name: 'ok', path: 'a'.repeat(501) })).toThrow();
  });

  it('persists created repos non-synthetic and round-trips', () => {
    loadRepos();
    const created = createRepo({ name: 'demo', path: '/tmp/demo', language: 'Python' });
    expect(created.synthetic).toBe(false);
    expect(loadRepos().some((r: RepoEntry) => r.id === created.id)).toBe(true);
  });

  it('saveRepos persists and loadRepos reads back', () => {
    const entry: RepoEntry = {
      id: 'x1', name: 'n', path: '/p', description: '',
      language: 'Python', synthetic: false, createdAt: new Date().toISOString(),
    };
    saveRepos([entry]);
    expect(loadRepos()).toEqual([entry]);
  });
});
