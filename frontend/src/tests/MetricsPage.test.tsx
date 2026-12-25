import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { MetricsPage } from '@/pages/MetricsPage';
import * as investigations from '@/services/investigations';
import { TestAuth } from './testAuth';

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return { ...actual, getMetrics: vi.fn() };
});

const metricsFixture = {
  total: 3,
  by_status: { COMPLETED: 2, FAILED: 1 },
  test_outcomes: { FAILED: 2 },
  avg_duration_ms: 42000,
  generated_at: '2026-10-17T09:00:00Z',
};

function renderMetrics() {
  return render(
    <MemoryRouter>
      <TestAuth><MetricsPage /></TestAuth>
    </MemoryRouter>
  );
}

describe('MetricsPage', () => {
  beforeEach(() => {
    vi.mocked(investigations.getMetrics).mockResolvedValue(metricsFixture);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders real counts from the metrics endpoint', async () => {
    renderMetrics();

    await waitFor(() => expect(screen.getByText('3')).toBeTruthy());
    expect(screen.getByText(/Total investigations/i)).toBeTruthy();
    expect(screen.getAllByText(/COMPLETED/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('2', { exact: true }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/FAILED/i).length).toBeGreaterThanOrEqual(1);
  });

  it('shows an honest empty state when nothing has run yet', async () => {
    vi.mocked(investigations.getMetrics).mockResolvedValue({
      total: 0,
      by_status: {},
      test_outcomes: {},
      avg_duration_ms: null,
      generated_at: '2026-10-17T09:00:00Z',
    });

    renderMetrics();

    await waitFor(() => expect(screen.getByText(/No investigations yet/i)).toBeTruthy());
  });

  it('formats a duration under a minute in seconds', async () => {
    renderMetrics();

    await waitFor(() => expect(screen.getByText(/42s/i)).toBeTruthy());
  });
});
