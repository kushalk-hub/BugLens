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

export interface ContextPack {
  schema_version: 'buglens.context-pack.v1';
  project_id: string;
  investigation_id: string;
  issue: {
    title: string;
    description: string;
    reproduction_steps: string | null;
    stack_trace: string | null;
    source: string;
    jira_key: string | null;
  };
  historical_evidence: Array<{
    evidence_id: string;
    source_type: SourceType;
    title: string;
    source_url: string | null;
    score: number;
    snippet: string;
    synthetic: boolean;
  }>;
  code_context: {
    repository_url: string | null;
    revision: string | null;
    locations: CodeLocation[];
    graph_status: 'AVAILABLE' | 'UNAVAILABLE' | 'NOT_CONFIGURED';
  };
  observability: { status: 'AVAILABLE' | 'UNAVAILABLE' | 'NOT_CONFIGURED'; metrics: Array<Record<string, unknown>>; diagnostics: string[] };
  risk_signals: Array<{ name: string; status: 'AVAILABLE' | 'UNAVAILABLE' | 'NOT_CONFIGURED'; value: number | null; unit: string | null; evidence_ids: string[]; explanation: string }>;
  unknowns: string[];
  provenance: Array<{ evidence_id: string; source: string; reference: string | null; revision: string | null }>;
  limitations: string[];
}

export interface RetrievalDiagnostics {
  retrieval_methods?: string[];
  reranker?: string;
  embedding_backend?: string;
  sources_requested?: string[] | null;
  sources_searched?: string[];
  sources_unavailable?: Record<string, string>;
  failures?: string[];
  fused_candidates?: number;
}

export interface LLMCallTelemetry {
  provider: string;
  model: string;
  latency_ms: number;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  succeeded: boolean;
  error: string | null;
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
  context_pack?: ContextPack | null;
  llm_calls?: LLMCallTelemetry[];
  policy_version: string;
  generated_at: string;
}
