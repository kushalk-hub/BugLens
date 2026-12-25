import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SubmitBugPage } from '@/pages/SubmitBugPage';
import * as investigations from '@/services/investigations';
import type { InvestigationSummary } from '@/types';
import { TestAuth } from './testAuth';

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return {
    ...actual,
    createInvestigation: vi.fn(),
    rememberInvestigation: vi.fn(),
  };
});

const mockNavigate = vi.fn();
vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router-dom')>();
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

function renderPage() {
  return render(
    <MemoryRouter>
      <TestAuth><SubmitBugPage /></TestAuth>
    </MemoryRouter>
  );
}

describe('SubmitBugPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('blocks submit with required-field errors when empty', async () => {
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }));

    await waitFor(() => {
      expect(screen.getByText('Title is required')).toBeInTheDocument();
      expect(screen.getByText('Description is required')).toBeInTheDocument();
    });
    expect(investigations.createInvestigation).not.toHaveBeenCalled();
  });

  it('submits and navigates to the new investigation on success', async () => {
    const summary: InvestigationSummary = {
      id: '11111111-2222-4333-8444-555555555555',
      status: 'PENDING',
      verification_status: null,
      repo_url: null,
      commit_sha: null,
      created_at: '2026-10-15T10:00:00Z',
      updated_at: '2026-10-15T10:00:00Z',
    };
    vi.mocked(investigations.createInvestigation).mockResolvedValue(summary);

    const { container } = renderPage();
    const titleInput = container.querySelector('#title') as HTMLInputElement;
    const descInput = container.querySelector('#description') as HTMLTextAreaElement;
    fireEvent.change(titleInput, { target: { value: 'Blueprint prefix lost' } });
    fireEvent.change(descInput, { target: { value: 'Child route missing parent prefix' } });
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }));

    await waitFor(() => {
      expect(investigations.createInvestigation).toHaveBeenCalledTimes(1);
      expect(mockNavigate).toHaveBeenCalledWith(`/investigations/${summary.id}`);
    });
  });

  it('shows an error banner when the API rejects the submit', async () => {
    const { ApiError } = await import('@/services/apiClient');
    vi.mocked(investigations.createInvestigation).mockRejectedValue(
      new ApiError('VALIDATION_ERROR', 'Request validation failed.', 400, [
        { field: 'title', issue: 'must not be empty' },
      ])
    );

    const { container } = renderPage();
    fireEvent.change(container.querySelector('#title') as HTMLInputElement, {
      target: { value: 'x' },
    });
    fireEvent.change(container.querySelector('#description') as HTMLTextAreaElement, {
      target: { value: 'y' },
    });
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      // Server detail appears both as a field error and inside the banner
      expect(screen.getAllByText('must not be empty').length).toBeGreaterThanOrEqual(2);
    });
  });
});
