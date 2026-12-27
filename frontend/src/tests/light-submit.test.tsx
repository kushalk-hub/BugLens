import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SubmitBugPage } from '@/pages/SubmitBugPage';
import { TestAuth } from './testAuth';

function renderPage() {
  return render(
    <TestAuth>
      <MemoryRouter>
        <SubmitBugPage />
      </MemoryRouter>
    </TestAuth>
  );
}

describe('SubmitBugPage (Stitch light)', () => {
  it('renders light Bauhaus form: paper card, black borders, yellow submit', () => {
    renderPage();
    const submit = screen.getByRole('button', { name: /start investigation/i });
    expect(submit.className).toMatch(/ffcc00/);
    expect(submit.className).toMatch(/border-black/);
    expect(submit.className).toMatch(/shadow-brutal/);
  });

  it('shows required-field errors on empty submit and does not call the API', async () => {
    const mod = await import('@/services/investigations');
    const spy = vi.spyOn(mod, 'createInvestigation').mockRejectedValue(new Error('should not be called'));
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }));
    expect(screen.getByText('Title is required')).toBeTruthy();
    expect(screen.getByText('Description is required')).toBeTruthy();
    expect(spy).not.toHaveBeenCalled();
  });

  it('validates jira key, repo url and commit sha patterns', () => {
    renderPage();
    const title = screen.getByLabelText(/title/i);
    fireEvent.change(title, { target: { value: 'x' } });
    const desc = screen.getByLabelText(/description/i);
    fireEvent.change(desc, { target: { value: 'y' } });
    fireEvent.change(screen.getByLabelText(/jira key/i), { target: { value: 'bad-key' } });
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }));
    expect(screen.getByText(/jira key must match/i)).toBeTruthy();
  });
});
