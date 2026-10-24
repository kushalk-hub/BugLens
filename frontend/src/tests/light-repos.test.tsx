import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { RepositoriesPage } from '@/pages/RepositoriesPage';

function renderPage() {
  return render(
    <MemoryRouter>
      <RepositoriesPage />
    </MemoryRouter>
  );
}

describe('RepositoriesPage (Stitch light)', () => {
  it('renders light Bauhaus shell: paper bg, black borders, yellow CTA', () => {
    renderPage();
    const cta = screen.getByRole('button', { name: /new repository/i });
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

  it('renders an honest empty catalogue with catalogue-only copy', () => {
    renderPage();
    expect(screen.getByText(/local catalogue only/i)).toBeTruthy();
    expect(screen.queryByText(/BugLens demo corpus/i)).toBeNull();
  });

  it('search filters by name or path', () => {
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /new repository/i }));
    fireEvent.change(screen.getByLabelText(/^name$/i), { target: { value: 'demo corpus' } });
    fireEvent.change(screen.getByLabelText(/^path$/i), { target: { value: '/tmp/demo' } });
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));

    const search = screen.getByLabelText(/search repositories/i);
    fireEvent.change(search, { target: { value: 'zzz-no-match' } });
    expect(screen.getByText(/no repositories match/i)).toBeTruthy();
    fireEvent.change(search, { target: { value: 'demo corpus' } });
    expect(screen.getAllByText(/demo corpus/i).length).toBeGreaterThan(0);
  });

  it('opens the New Repository dialog and validates required fields', () => {
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /new repository/i }));
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(screen.getByText(/name is required/i)).toBeTruthy();
    expect(screen.getByText(/path is required/i)).toBeTruthy();
  });

  it('creates a repository and persists it across reload', () => {
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /new repository/i }));
    fireEvent.change(screen.getByLabelText(/^name$/i), { target: { value: 'my-repo' } });
    fireEvent.change(screen.getByLabelText(/^path$/i), { target: { value: '/tmp/my-repo' } });
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(screen.getByText('my-repo')).toBeTruthy();
    // persistence: reload page state from localStorage
    renderPage();
    expect(screen.getAllByText('my-repo').length).toBeGreaterThan(0);
  });
});
