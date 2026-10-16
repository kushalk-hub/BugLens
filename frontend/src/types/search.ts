import type { SourceType } from './enums';
import type { HistoryMatch } from './report';

export interface SearchRequest {
  query: string;
  sources?: SourceType[] | null;
  top_k?: number;
  investigation_id?: string | null;
}

export interface SearchResponse {
  query: string;
  results: HistoryMatch[];
  retrieval_methods: string[];
  reranker: string;
  embedding_backend: string;
  sources_requested: string[] | null;
  sources_searched: string[];
  sources_unavailable: Record<string, string>;
  fused_candidates: number;
  failures: string[];
  elapsed_ms: number;
  generated_at: string;
}
