import { BASE_URL, request } from './apiClient';
import type {
  InvestigationCreateRequest,
  InvestigationStatusResponse,
  InvestigationSummary,
  MetricsResponse,
  ReportResponse,
  GraphifyMetaResponse,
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

export async function getRecentInvestigations(): Promise<RecentInvestigation[]> {
  const remembered = getRememberedInvestigations();
  return Promise.all(remembered.map(async (item) => {
    try {
      const status = await getInvestigation(item.id);
      return { ...item, status: status.status, verification_status: status.verification_status, repo_url: status.repo_url, commit_sha: status.commit_sha, updated_at: status.updated_at };
    } catch {
      return item;
    }
  }));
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

export const getMetrics = (): Promise<MetricsResponse> =>
  request<MetricsResponse>('/metrics');

export const getGraphifyMeta = (id: string): Promise<GraphifyMetaResponse> =>
  request<GraphifyMetaResponse>(`/investigations/${id}/graphify/meta`);

export function getGraphifyUrl(id: string): string {
  return `${BASE_URL}/investigations/${id}/graphify`;
}

export const getGraphifyReport = (id: string): Promise<string> =>
  fetch(`${BASE_URL}/investigations/${id}/graphify/report`)
    .then((res) => {
      if (!res.ok) throw new Error(`Graphify report unavailable (HTTP ${res.status}).`);
      return res.text();
    });

export async function probeGraphify(url: string, timeoutMs = 150_000): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}
