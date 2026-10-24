import { BASE_URL, request } from './apiClient';
import type {
  InvestigationCreateRequest,
  InvestigationListItem,
  InvestigationStatusResponse,
  InvestigationSummary,
  MetricsResponse,
  ReportResponse,
  GraphifyMetaResponse,
  PatchProposalResponse,
  VerificationResponse,
  DraftPRResponse,
} from '@/types';

const RECENT_IDS_KEY = 'buglens.recent-investigations';

export interface RecentInvestigation extends InvestigationSummary {
  title: string;
}

export function rememberInvestigation(summary: InvestigationSummary, title: string): void {
  try {
    const current = getRememberedInvestigations();
    const next = [{ ...summary, title }, ...current.filter((item) => item.id !== summary.id)].slice(0, 30);
    window.localStorage.setItem(RECENT_IDS_KEY, JSON.stringify(next));
  } catch {
    // Storage can be unavailable in private browsing; creation still succeeds.
  }
}

export function getRememberedInvestigations(): RecentInvestigation[] {
  try {
    const value: unknown = JSON.parse(window.localStorage.getItem(RECENT_IDS_KEY) ?? '[]');
    return Array.isArray(value) ? value.filter((item): item is RecentInvestigation =>
      typeof item?.id === 'string' && typeof item?.title === 'string' && typeof item?.created_at === 'string'
    ) : [];
  } catch {
    return [];
  }
}

export async function getHealth(): Promise<{ status: 'ok' | 'degraded' | 'down'; version: string; components: { database: string; llm: string }; time: string }> {
  return request('/health');
}

export async function getRecentInvestigations(projectId?: string): Promise<RecentInvestigation[]> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  const items = await request<InvestigationListItem[]>(`/investigations${suffix}`);
  return items.map((item) => ({ ...item, title: item.title }));
}

export const createInvestigation = (body: InvestigationCreateRequest): Promise<InvestigationSummary> =>
  request<InvestigationSummary>('/investigations', {
    method: 'POST',
    body: JSON.stringify(body),
  });

export const getInvestigation = (id: string): Promise<InvestigationStatusResponse> =>
  request<InvestigationStatusResponse>(`/investigations/${id}`);

export const getReport = (id: string): Promise<ReportResponse> =>
  request<ReportResponse>(`/investigations/${id}/report`);

export const proposePatch = (id: string, provider: 'llm' | 'heuristic' = 'llm'): Promise<PatchProposalResponse> =>
  request<PatchProposalResponse>(`/investigations/${id}/propose`, {
    method: 'POST',
    body: JSON.stringify({ provider }),
  });

export const verifyCandidate = (id: string): Promise<VerificationResponse> =>
  request<VerificationResponse>(`/investigations/${id}/verify`, {
    method: 'POST',
    body: JSON.stringify({}),
  });

export const createDraftPR = (id: string): Promise<DraftPRResponse> =>
  request<DraftPRResponse>(`/investigations/${id}/draft-pr`, {
    method: 'POST',
    body: JSON.stringify({}),
  });

export const getMetrics = (projectId?: string): Promise<MetricsResponse> =>
  request<MetricsResponse>(`/metrics${projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''}`);

export const getGraphifyMeta = (id: string): Promise<GraphifyMetaResponse> =>
  request<GraphifyMetaResponse>(`/investigations/${id}/graphify/meta`);

export function getGraphifyUrl(id: string): string {
  return `${BASE_URL}/investigations/${id}/graphify`;
}

export async function probeGraphify(url: string, timeoutMs = 150_000): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { signal: controller.signal, credentials: 'include' });
  } finally {
    clearTimeout(timer);
  }
}
