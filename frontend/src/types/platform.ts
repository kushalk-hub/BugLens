export type RepositoryStatus = 'REGISTERED' | 'CLONING' | 'INDEXING' | 'READY' | 'FAILED';

export interface Repository {
  id: string;
  project_id: string;
  name: string;
  url: string;
  branch: string;
  status: RepositoryStatus;
  commit_sha: string | null;
  files_indexed: number;
  symbols_indexed: number;
  edges_indexed: number;
  last_error: string | null;
  indexed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentationPage {
  id: string;
  project_id: string;
  investigation_id: string | null;
  title: string;
  slug: string;
  body_markdown: string;
  status: 'DRAFT' | 'PUBLISHED';
  generated_from: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  published_at: string | null;
}

export interface RiskModule {
  name: string;
  defect_count: number;
  share: number;
  unresolved: number;
  risk_score: number;
}

export interface RiskEvidence {
  signal: string;
  value: string;
  weight: number;
  detail: string;
}

export interface RiskRecommendation {
  action: string;
  rationale: string;
}

export interface RiskAnalysis {
  id: string;
  project_id: string;
  repository_id: string | null;
  scope: string;
  score: number;
  level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  modules: RiskModule[];
  evidence: RiskEvidence[];
  recommendations: RiskRecommendation[];
  inputs: Record<string, unknown>;
  created_at: string;
}
