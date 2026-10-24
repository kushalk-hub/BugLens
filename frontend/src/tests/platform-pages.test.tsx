import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '@/contexts/AuthContext';
import { DeveloperConfluencePage } from '@/pages/DeveloperConfluencePage';
import { RiskAnalysisPage } from '@/pages/RiskAnalysisPage';

vi.mock('@/services/platform', () => ({
  listDocumentation: vi.fn().mockResolvedValue([]),
  generateDocumentation: vi.fn(),
  publishDocumentation: vi.fn(),
  unpublishDocumentation: vi.fn(),
  listRiskAnalyses: vi.fn().mockResolvedValue([]),
  analyzeRisk: vi.fn(),
  listRepositories: vi.fn().mockResolvedValue([]),
}));

vi.mock('@/services/investigations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/investigations')>();
  return {
    ...actual,
    getRecentInvestigations: vi.fn().mockResolvedValue([]),
  };
});

function renderWithProviders(node: React.ReactNode) {
  return render(
    <AuthProvider>
      <MemoryRouter>{node}</MemoryRouter>
    </AuthProvider>
  );
}

describe('Stage 1 platform pages', () => {
  it('renders the Developer Confluence empty state', async () => {
    renderWithProviders(<DeveloperConfluencePage />);
    expect(await screen.findByText('Developer Confluence')).toBeTruthy();
    expect(await screen.findByText(/No documentation yet/i)).toBeTruthy();
    expect(screen.getByRole('button', { name: /generate draft/i })).toBeTruthy();
  });

  it('renders the Proactive Risk Analysis empty state', async () => {
    renderWithProviders(<RiskAnalysisPage />);
    expect(await screen.findByText('Proactive Risk Analysis')).toBeTruthy();
    expect(await screen.findByText(/No risk analysis yet/i)).toBeTruthy();
    expect(screen.getAllByRole('button', { name: /run analysis/i }).length).toBeGreaterThan(0);
  });
});
