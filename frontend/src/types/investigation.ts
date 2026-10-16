import type { InvestigationStatus, SourceType, StepStatus, VerificationStatus } from './enums';

export interface InvestigationCreateRequest {
  title: string;
  description: string;
  repro_steps?: string | null;
  stack_trace?: string | null;
  source?: SourceType;
  jira_key?: string | null;
  repo_url?: string | null;
  commit_sha?: string | null;
  sources?: SourceType[] | null;
}

export interface InvestigationStep {
  name: string;
  status: StepStatus;
  started_at: string | null;
  finished_at: string | null;
  error: string | null;
}

export interface InvestigationSummary {
  id: string;
  status: InvestigationStatus;
  verification_status: VerificationStatus | null;
  repo_url: string | null;
  commit_sha: string | null;
  created_at: string;
  updated_at: string;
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
