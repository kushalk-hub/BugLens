import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { RepositoriesPage } from '@/pages/RepositoriesPage';
import { saveRepos } from '@/services/repoStore';

function renderPage() {
  return render(
    <MemoryRouter>
      <RepositoriesPage />
    </MemoryRouter>
  );
}

describe('RepositoriesPage (strict card contract)', () => {
  it('renders only localStorage fields and no fabricated indexing content', () => {
    renderPage();
    expect(screen.getByRole('heading', { name: /^repositories$/i })).toBeTruthy();
    const body = document.body.textContent ?? '';
    expect(body).not.toMatch(/files indexed/i);
    expect(body).not.toMatch(/last sync/i);
    expect(body).not.toMatch(/SHA:/);
    expect(body).not.toMatch(/indexing\.\.\./i);
    expect(body).not.toMatch(/AST trees/i);
  });

  it('shows catalogue-only copy and an honest empty state (no synthetic seeds)', () => {
    renderPage();
    expect(screen.getByText(/local catalogue only/i)).toBeTruthy();
    expect(screen.getByText(/connect your first repository/i)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/synthetic/i);
  });

  it('search filters by name or path', () => {
    saveRepos([{
      id: 'r1', name: 'tinyroute', path: '/tmp/tinyroute', description: '',
      language: 'Python', synthetic: false, createdAt: new Date().toISOString(),
    }]);
    renderPage();
    const search = screen.getByLabelText(/search repositories/i);
    fireEvent.change(search, { target: { value: 'zzz-no-match' } });
    expect(screen.getByText(/no repositories match/i)).toBeTruthy();
    fireEvent.change(search, { target: { value: 'tinyroute' } });
    expect(screen.getByText('tinyroute')).toBeTruthy();
  });
});
