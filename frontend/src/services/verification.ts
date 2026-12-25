import { request } from './apiClient';

export interface ImpactAnalysisResponse {
  investigation_id: string;
  status: string;
  changed_files: string[];
  impacted_tests: string[];
  impacted_symbols: string[];
  reasons: string[];
  graph_evidence?: Record<string, unknown>;
  graph_sources?: string[];
}

export interface PatchProposalResponse {
  investigation_id: string;
  status: string;
  summary: string;
  candidate_files: string[];
  diff: string;
  validation: { passed: boolean; notes: string[] };
  sandbox: Record<string, unknown>;
  confidence: string;
  notes?: string | null;
}

export interface VerificationResponse {
  investigation_id: string;
  status: string;
  previous_commit: string;
  fixed_commit: string;
  tests_run: string[];
  baseline: { outcome: string; exit_code: number | null; duration_ms: number | null; stdout: string; stderr: string };
  after: { outcome: string; exit_code: number | null; duration_ms: number | null; stdout: string; stderr: string };
  created_at: string;
}

export interface ReviewDecisionResponse {
  investigation_id: string;
  decision: string;
  actor_email: string;
  review_note?: string | null;
  recorded_at: string;
}

export const getImpact = (id: string) => request<ImpactAnalysisResponse>(`/investigations/${id}/impact`);
export const proposePatch = (id: string, body: any = {}) => request<PatchProposalResponse>(`/investigations/${id}/propose`, { method: 'POST', body: JSON.stringify(body) });
export const verifyInvestigation = (id: string, body: any) => request<VerificationResponse>(`/investigations/${id}/verify`, { method: 'POST', body: JSON.stringify(body) });
export const recordReview = (id: string, body: any) => request<ReviewDecisionResponse>(`/investigations/${id}/review`, { method: 'POST', body: JSON.stringify(body) });
export const createDraftPR = (id: string, body: any) => request<any>(`/investigations/${id}/draft-pr`, { method: 'POST', body: JSON.stringify(body) });
