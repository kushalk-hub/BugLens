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

  it('shows synthetic tags and catalogue-only copy', () => {
    renderPage();
    expect(screen.getAllByText(/synthetic/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/local catalogue only/i)).toBeTruthy();
  });

  it('search filters by name or path', () => {
    renderPage();
    const search = screen.getByLabelText(/search repositories/i);
    fireEvent.change(search, { target: { value: 'zzz-no-match' } });
    expect(screen.getByText(/no repositories match/i)).toBeTruthy();
  });
});
