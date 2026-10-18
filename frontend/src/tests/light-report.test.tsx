import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ReportPage } from '@/pages/ReportPage';
import { GraphView } from '@/components/GraphView';

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return { ...actual, getReport: vi.fn(), getGraphifyUrl: (id: string) => `http://x/graphify/${id}`, getGraphifyMeta: vi.fn().mockResolvedValue({ available: true, origin: 'graphify-labs', schema_version: 'graphify-labs', files: 6, symbols: 12, edges: 9, invalid_files: 0, truncated: false, dropped_symbols: 0, dropped_files: 0 }) };
});

function renderReport() {
  return render(
    <MemoryRouter initialEntries={['/investigations/abc/report']}>
      <Routes>
        <Route path="/investigations/:id/report" element={<ReportPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe('ReportPage (Stitch light)', () => {
  beforeEach(() => { vi.clearAllMocks(); });
  afterEach(() => { vi.unstubAllGlobals(); });

  it('renders light hero with real bug title and honest empty states', async () => {
    const mod = await import('@/services/investigations');
    vi.mocked(mod.getReport).mockResolvedValue({
      investigation_id: 'abc', bug: { title: 'Prefix lost', description: 'Child route missing parent prefix' },
      commit_sha: null, test_outcome: 'NOT_RUN', verification_status: 'NEEDS_REVIEW', review_decision: 'PENDING',
      facts: [], hypotheses: [], unknowns: [], history_matches: [], code_locations: [], test_runs: [],
      limitations: ['No tests were run.'], policy_version: 'v1', generated_at: '2026-10-15T10:00:00Z',
    });
    renderReport();
    await waitFor(() => expect(screen.getByText('Prefix lost')).toBeTruthy());
    expect(screen.getByText('No hypotheses were generated.')).toBeTruthy();
    expect(screen.getByText('No code locations identified for this investigation.')).toBeTruthy();
    expect(screen.getByText('No similar historical reports found.')).toBeTruthy();
    expect(screen.getAllByText('No tests were run.').length).toBeGreaterThan(0);
  });

  it('409 shows report-not-ready with auto-retry; 404 shows unknown investigation', async () => {
    const { ApiError } = await import('@/services/apiClient');
    const mod = await import('@/services/investigations');
    vi.mocked(mod.getReport).mockRejectedValueOnce(new ApiError('CONFLICT', 'report not ready', 409));
    renderReport();
    await waitFor(() => expect(screen.getByText(/report not ready — investigation still running/i)).toBeTruthy());
    vi.mocked(mod.getReport).mockRejectedValue(new ApiError('NOT_FOUND', 'No such investigation.', 404));
    renderReport();
    await waitFor(() => expect(screen.getByText(/unknown investigation/i)).toBeTruthy());
  });
});

describe('GraphView (Stitch light)', () => {
  beforeEach(() => { vi.stubGlobal('fetch', vi.fn()); });
  afterEach(() => { vi.unstubAllGlobals(); });

  it('renders iframe only after successful html probe with least-privilege sandbox', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response('<html></html>', { status: 200, headers: { 'content-type': 'text/html' } }));
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => expect(screen.getByTitle('Repository graph')).toBeTruthy());
    const iframe = screen.getByTitle('Repository graph') as HTMLIFrameElement;
    expect(iframe.getAttribute('sandbox')).toBe('allow-scripts');
  });

  it('json error body shows honest unavailable state, never enters iframe', async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ error: { code: 'SANDBOX_ERROR' } }), { status: 503, headers: { 'content-type': 'application/json' } }));
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => expect(screen.getByText(/unavailable/i)).toBeTruthy());
    expect(screen.queryByTitle('Repository graph')).toBeNull();
  });
});
