import type { InvestigationStatus, SourceType, StepStatus, VerificationStatus } from './enums';

export interface InvestigationCreateRequest {
  project_id?: string | null;
  title: string;
  description: string;
  repro_steps?: string | null;
  stack_trace?: string | null;
  source?: SourceType;
  jira_key?: string | null;
  repo_url?: string | null;
  commit_sha?: string | null;
}

export interface InvestigationStep {
  name: string;
  status: StepStatus;
  /** Lifecycle stage key: 'submit' | 'retrieve' | 'localize' | 'plan' | 'graph' | 'tests' | 'report'. */
  key?: string | null;
  /** What the stage actually produced, in the reader's words. */
  summary?: string | null;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
}

export interface InvestigationSummary {
  id: string;
  project_id?: string | null;
  status: InvestigationStatus;
  verification_status: VerificationStatus | null;
  repo_url: string | null;
  commit_sha: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvestigationListItem extends InvestigationSummary {
  title: string;
}

export interface InvestigationStatusResponse {
  id: string;
  status: InvestigationStatus;
  verification_status: VerificationStatus | null;
  repo_url: string | null;
  commit_sha: string | null;
  steps: InvestigationStep[];
  created_at: string;
  updated_at: string;
}

/** Mirrors shared.api_contracts.models.MetricsResponse. */
export interface MetricsResponse {
  total: number;
  by_status: Record<string, number>;
  test_outcomes: Record<string, number>;
  avg_duration_ms: number | null;
  generated_at: string;
}

/** Mirrors shared.api_contracts.models.GraphifyMetaResponse. */
export interface GraphifyMetaResponse {
  available: boolean;
  /** Which renderer produced the page: 'graphify-labs' | 'buglens' | 'unknown'. */
  origin: string;
  schema_version: string | null;
  files: number;
  symbols: number;
  edges: number;
  invalid_files: number;
  truncated: boolean;
  dropped_symbols: number;
  dropped_files: number;
}
