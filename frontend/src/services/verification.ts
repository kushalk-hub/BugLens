import { request } from './apiClient';

export interface ImpactEdge {
  src: string;
  dst: string;
  edge_type: string;
  depth: number;
  source: string;
}

export interface ImpactAnalysisResponse {
  investigation_id: string;
  repo: string;
  graph_version: string;
  direct: ImpactEdge[];
  transitive: ImpactEdge[];
  affected_tests: string[];
  disclaimer: string;
}

export interface PatchProposalResponse {
  investigation_id: string;
  diff: string;
  files_changed: string[];
  agent_runtime: string;
  ran_tests: boolean;
}

export interface TestRunRecord {
  outcome: string;
  exit_code: number | null;
  duration_ms: number | null;
  stdout: string | null;
  stderr: string | null;
  command?: string | null;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface VerificationResponse {
  investigation_id: string;
  verdict: string;
  reasons: string[];
  baseline_run: TestRunRecord | null;
  candidate_run: TestRunRecord | null;
  integrity: Record<string, unknown> | null;
  policy_version: string;
}

export interface ReviewDecisionResponse {
  investigation_id: string;
  decision: string;
  reviewer: string;
  notes: string;
  decided_at: string;
}

export interface DraftPRResponse {
  investigation_id: string;
  pr_url: string;
  pr_number: number | null;
  draft: boolean;
  merged: boolean;
  body: string;
}

export interface VerificationRequest {
  candidate_patch?: string;
  candidate_sha?: string;
  command?: string;
  policy_version?: string;
}

export interface ReviewDecisionRequest {
  decision: 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED' | 'PENDING';
  reviewer?: string;
  notes?: string;
}

export interface DraftPRRequest {
  target_repo?: string;
  title?: string;
}

export const getImpact = (id: string) => request<ImpactAnalysisResponse>(`/investigations/${id}/impact`);
export const proposePatch = (id: string, body: { provider?: string } = {}) =>
  request<PatchProposalResponse>(`/investigations/${id}/propose`, { method: 'POST', body: JSON.stringify(body) });
export const verifyInvestigation = (id: string, body: VerificationRequest = {}) =>
  request<VerificationResponse>(`/investigations/${id}/verify`, { method: 'POST', body: JSON.stringify(body) });
export const recordReview = (id: string, body: ReviewDecisionRequest) =>
  request<ReviewDecisionResponse>(`/investigations/${id}/review`, { method: 'POST', body: JSON.stringify(body) });
export const createDraftPR = (id: string, body: DraftPRRequest = {}) =>
  request<DraftPRResponse>(`/investigations/${id}/draft-pr`, { method: 'POST', body: JSON.stringify(body) });
