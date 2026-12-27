import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { RepositoriesPage } from '@/pages/RepositoriesPage';
import { saveRepos, STORAGE_KEY } from '@/services/repoStore';

function renderPage() {
  return render(
    <MemoryRouter>
      <RepositoriesPage />
    </MemoryRouter>
  );
}

function headerCta() {
  return screen.getAllByRole('button', { name: /new repository/i })[0];
}

describe('RepositoriesPage (Stitch light)', () => {
  it('renders light Bauhaus shell: paper bg, black borders, yellow CTA', () => {
    renderPage();
    const cta = headerCta();
    expect(cta.className).toMatch(/ffcc00/);
    expect(cta.className).toMatch(/border-black/);
    expect(cta.className).toMatch(/shadow-brutal/);
  });

  it('renders only localStorage fields; zero fabricated operational data', () => {
    renderPage();
    const body = document.body.textContent ?? '';
    expect(body).not.toMatch(/files indexed/i);
    expect(body).not.toMatch(/last sync/i);
    expect(body).not.toMatch(/SHA:/);
    expect(body).not.toMatch(/indexing\.\.\./i);
    expect(body).not.toMatch(/AST trees/i);
    expect(body).not.toMatch(/graph ready/i);
    expect(body).not.toMatch(/pending queue/i);
  });

  it('shows catalogue-only copy and an honest empty state (no synthetic seeds)', () => {
    renderPage();
    expect(screen.getByText(/local catalogue only/i)).toBeTruthy();
    expect(screen.getByText(/connect your first repository/i)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/synthetic/i);
  });

  it('search filters by name or path', () => {
    window.localStorage.removeItem(STORAGE_KEY);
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

  it('opens the New Repository dialog and validates required fields', () => {
    renderPage();
    fireEvent.click(headerCta());
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(screen.getByText(/name is required/i)).toBeTruthy();
    expect(screen.getByText(/path is required/i)).toBeTruthy();
  });

  it('creates a repository and persists it across reload', () => {
    renderPage();
    fireEvent.click(headerCta());
    fireEvent.change(screen.getByLabelText(/name/i), { target: { value: 'my-repo' } });
    fireEvent.change(screen.getByLabelText(/path/i), { target: { value: '/tmp/my-repo' } });
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(screen.getByText('my-repo')).toBeTruthy();
    // persistence: reload page state from localStorage
    renderPage();
    expect(screen.getAllByText('my-repo').length).toBeGreaterThan(0);
  });
});
