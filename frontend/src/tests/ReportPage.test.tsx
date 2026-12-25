import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ReportPage } from '@/pages/ReportPage';
import * as investigations from '@/services/investigations';
import type { ReportResponse } from '@/types';

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return {
    ...actual,
    getReport: vi.fn(),
    getGraphifyMeta: vi.fn().mockResolvedValue({
      available: true,
      origin: 'graphify-labs',
      schema_version: 'graphify-labs',
      files: 6,
      symbols: 12,
      edges: 9,
      invalid_files: 0,
      truncated: false,
      dropped_symbols: 0,
      dropped_files: 0,
    }),
    getGraphifyReport: vi.fn().mockResolvedValue(undefined),
  };
});

const baseReport: ReportResponse = {
  investigation_id: '11111111-2222-4333-8444-555555555555',
  bug: { title: 'Prefix lost', description: 'Child route missing parent prefix' },
  commit_sha: 'a1b2c3d',
  test_outcome: 'NOT_RUN',
  verification_status: 'NEEDS_REVIEW',
  review_decision: 'PENDING',
  facts: ['User-reported issue: Prefix lost'],
  hypotheses: [{ statement: 'May involve blueprints.py', status: 'PROPOSED', confidence: null }],
  unknowns: ['Root cause unverified'],
  history_matches: [
    {
      record_id: 'r1',
      title: 'Old prefix bug',
      source_url: null,
      source_type: 'RCA',
      score: 0.83,
      snippet: 'prefix handling',
      synthetic: true,
      affected_files: ['src/tinyroute/blueprints.py'],
    },
  ],
  code_locations: [
    {
      file_path: 'sample_repo/src/tinyroute/blueprints.py',
      symbol: 'register_blueprint',
      start_line: 17,
      end_line: 29,
      reason: 'history hint; not proof',
    },
  ],
  test_runs: [],
  limitations: ['No tests were run.'],
  policy_version: 'v1',
  generated_at: '2026-10-15T10:00:00Z',
};

function renderReport() {
  return render(
    <MemoryRouter initialEntries={['/investigations/abc/report']}>
      <Routes>
        <Route path="/investigations/:id/report" element={<ReportPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe('ReportPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders facts, hypotheses, unknowns and code locations', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue(baseReport);
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('Prefix lost')).toBeInTheDocument();
    });
    expect(screen.getByText('User-reported issue: Prefix lost')).toBeInTheDocument();
    expect(screen.getByText('May involve blueprints.py')).toBeInTheDocument();
    expect(screen.getByText('Root cause unverified')).toBeInTheDocument();
    expect(screen.getByText('register_blueprint')).toBeInTheDocument();
  });

  it('names the model that produced the hypotheses', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue({
      ...baseReport,
      llm_calls: [
        {
          provider: 'openrouter',
          model: 'nvidia/nemotron-3:free',
          latency_ms: 23904.9,
          prompt_tokens: 508,
          completion_tokens: 1447,
          succeeded: true,
          error: null,
        },
      ],
    });
    renderReport();

    await waitFor(() => {
      expect(screen.getByText(/REASONED BY nvidia\/nemotron-3:free/)).toBeInTheDocument();
    });
    expect(screen.getByText(/23\.9s/)).toBeInTheDocument();
    expect(screen.queryByText(/deterministic investigation template/i)).toBeNull();
  });

  it('says the hypotheses are the template when the model call was discarded', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue({
      ...baseReport,
      llm_calls: [
        {
          provider: 'openrouter',
          model: 'openrouter/free',
          latency_ms: 812,
          prompt_tokens: 0,
          completion_tokens: 0,
          succeeded: false,
          error: 'TimeoutError: LLM call exceeded 60.0s wall-clock limit',
        },
      ],
    });
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('DETERMINISTIC TEMPLATE — NO LLM PLAN')).toBeInTheDocument();
    });
    expect(screen.getByText(/deterministic investigation template/i)).toBeInTheDocument();
  });

  it('says no LLM call was recorded when the report has none', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue(baseReport);
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('DETERMINISTIC TEMPLATE — NO LLM PLAN')).toBeInTheDocument();
    });
    expect(screen.getByText(/No LLM call was recorded/i)).toBeInTheDocument();
  });

  it('renders flagged source locations at the full report width', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue(baseReport);
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('register_blueprint')).toBeInTheDocument();
    });
    const flagged = screen.getByRole('heading', { name: /flagged source locations/i })
      ?.closest('section');
    expect(flagged).not.toBeNull();
    // It must not be trapped in a 7/12 column any more.
    expect(flagged!.className).not.toMatch(/xl:col-span-7|xl:col-span-5/);
    expect(flagged!.className).toContain('xl:col-span-12');

    const factsRow = screen.getByRole('heading', { name: /verified facts/i })
      ?.closest('div[class*="border-2"]')
      ?.parentElement;
    const unknownsRow = screen.getByRole('heading', { name: /remaining unknowns/i })
      ?.closest('div[class*="border-2"]')
      ?.parentElement;
    expect(factsRow).not.toBeNull();
    expect(unknownsRow).not.toBeNull();
    // Facts and unknowns sit side by side on wide screens, so their shared row is
    // the same width as the table above them.
    expect(factsRow!.className).toContain('xl:grid-cols-2');
    expect(factsRow!.className).toContain('xl:col-span-12');
  });

  it('offers a working action instead of a dead diff button', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue(baseReport);
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('register_blueprint')).toBeInTheDocument();
    });
    expect(screen.queryByRole('button', { name: /view diff/i })).not.toBeInTheDocument();
    expect(screen.queryAllByRole('button', { name: /copy path/i }).length).toBeGreaterThan(0);
  });

  it('shows the SYNTHETIC tag for synthetic history matches', async () => {
    const { ApiError } = await import('@/services/apiClient');
    void ApiError;
    vi.mocked(investigations.getReport).mockResolvedValue(baseReport);
    renderReport();

    await waitFor(() => {
      expect(screen.getAllByText(/SYNTHETIC/i).length).toBeGreaterThan(0);
    });
  });

  it('always shows limitations', async () => {
    vi.mocked(investigations.getReport).mockResolvedValue({
      ...baseReport,
      limitations: ['Retrieval returned no matches.'],
    });
    renderReport();

    await waitFor(() => {
      expect(screen.getByText('Limitations & Caveats')).toBeInTheDocument();
      expect(screen.getByText('Retrieval returned no matches.')).toBeInTheDocument();
    });
  });

  it('shows unknown-investigation on 404, not a running report', async () => {
    const { ApiError } = await import('@/services/apiClient');
    vi.mocked(investigations.getReport).mockRejectedValue(
      new ApiError('NOT_FOUND', 'No such investigation.', 404)
    );
    renderReport();

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/unknown investigation/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/still running/i)).not.toBeInTheDocument();
  });

  it('shows report-not-ready with auto-retry on 409', async () => {
    const { ApiError } = await import('@/services/apiClient');
    vi.mocked(investigations.getReport).mockRejectedValue(
      new ApiError('CONFLICT', 'report not ready; investigation status is RUNNING', 409)
    );
    renderReport();

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/report not ready — investigation still running/i)).toBeInTheDocument();
    });
  });
});
