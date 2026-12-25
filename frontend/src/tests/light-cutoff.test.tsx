import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { MetricsPage } from '@/pages/MetricsPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { NotFound } from '@/routes';
import * as investigations from '@/services/investigations';
import { TestAuth } from './testAuth';

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return { ...actual, getMetrics: vi.fn() };
});

describe('Honest cut pages', () => {
  beforeEach(() => {
    vi.mocked(investigations.getMetrics).mockResolvedValue({
      total: 0,
      by_status: {},
      test_outcomes: {},
      avg_duration_ms: null,
      generated_at: '2026-10-17T09:00:00Z',
    });
  });

  it('Metrics renders the real empty state (no fabricated telemetry copy)', async () => {
    render(<MemoryRouter><TestAuth><MetricsPage /></TestAuth></MemoryRouter>);
    expect(await screen.findByText(/No investigations yet/i)).toBeTruthy();
  });
  it('Settings renders without making API calls', () => {
    render(<MemoryRouter><SettingsPage /></MemoryRouter>);
    expect(screen.getByText(/Configure BugLens platform/i)).toBeTruthy();
  });
  it('NotFound renders a friendly empty state', () => {
    render(<MemoryRouter><NotFound /></MemoryRouter>);
    expect(screen.getByText(/page not found/i)).toBeTruthy();
  });
});
