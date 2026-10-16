import type {
  HypothesisStatus,
  SourceType,
  TestOutcome,
  VerificationStatus,
  ReviewDecision,
} from './enums';

export interface Hypothesis {
  statement: string;
  status: HypothesisStatus;
  confidence: number | null;
}

export interface HistoryMatch {
  record_id: string;
  title: string;
  source_url: string | null;
  source_type: SourceType;
  score: number;
  snippet: string;
  synthetic: boolean;
  affected_files: string[];
  external_id?: string | null;
  space?: string | null;
  component?: string | null;
  section?: string | null;
  root_cause?: string | null;
  resolution?: string | null;
  source_modified_at?: string | null;
  rerank_score?: number | null;
}

export interface RetrievalDiagnostics {
  retrieval_methods: string[];
  reranker: string;
  embedding_backend: string;
  sources_requested: string[] | null;
  sources_searched: string[];
  sources_unavailable: Record<string, string>;
  failures: string[];
  fused_candidates: number;
  returned: number;
  ok: boolean;
}

export interface CodeLocation {
  file_path: string;
  symbol: string | null;
  start_line: number | null;
  end_line: number | null;
  reason: string;
}

export interface TestRun {
  command: string;
  commit_sha: string;
  outcome: TestOutcome;
  exit_code: number | null;
  passed: number | null;
  failed: number | null;
  skipped: number | null;
  duration_ms: number | null;
  stdout: string | null;
  stderr: string | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface ReportBugSummary {
  title: string;
  description: string;
}

export interface ReportResponse {
  investigation_id: string;
  bug: ReportBugSummary;
  commit_sha: string | null;
  test_outcome: TestOutcome;
  verification_status: VerificationStatus;
  review_decision: ReviewDecision;
  facts: string[];
  hypotheses: Hypothesis[];
  unknowns: string[];
  history_matches: HistoryMatch[];
  code_locations: CodeLocation[];
  test_runs: TestRun[];
  limitations: string[];
  retrieval?: RetrievalDiagnostics | null;
  policy_version: string;
  generated_at: string;
}
