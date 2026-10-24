import { request } from './apiClient';
import type {
  DocumentationPage,
  Repository,
  RiskAnalysis,
} from '@/types';

export function listRepositories(projectId?: string): Promise<Repository[]> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  return request<Repository[]>(`/repositories${suffix}`);
}

export function connectRepository(body: {
  project_id?: string | null;
  name?: string;
  url: string;
  branch: string;
}): Promise<Repository> {
  return request<Repository>('/repositories', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export function reindexRepository(repositoryId: string): Promise<Repository> {
  return request<Repository>(`/repositories/${repositoryId}/index`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export function listDocumentation(projectId?: string): Promise<DocumentationPage[]> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  return request<DocumentationPage[]>(`/documentation${suffix}`);
}

export function generateDocumentation(body: {
  project_id?: string | null;
  investigation_id: string;
  title?: string;
}): Promise<DocumentationPage> {
  return request<DocumentationPage>('/documentation', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export function publishDocumentation(pageId: string): Promise<DocumentationPage> {
  return request<DocumentationPage>(`/documentation/${pageId}/publish`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export function unpublishDocumentation(pageId: string): Promise<DocumentationPage> {
  return request<DocumentationPage>(`/documentation/${pageId}/unpublish`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export function listRiskAnalyses(projectId?: string): Promise<RiskAnalysis[]> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  return request<RiskAnalysis[]>(`/risk${suffix}`);
}

export function analyzeRisk(body: {
  project_id?: string | null;
  repository_id?: string | null;
}): Promise<RiskAnalysis> {
  return request<RiskAnalysis>('/risk/analyze', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}
