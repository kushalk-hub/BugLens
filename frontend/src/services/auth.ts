import { request, setCsrfToken } from './apiClient';
import type { InvestigationStatus } from '@/types';

export type ProjectRole = 'ADMIN' | 'PROJECT_MANAGER' | 'DEVELOPER' | 'QA_ENGINEER' | 'VIEWER';

export interface AuthProject {
  id: string;
  name: string;
  slug: string;
  role: ProjectRole;
}

export interface AuthSession {
  user: { id: string; email: string; display_name: string };
  csrf_token: string;
  projects: AuthProject[];
}

export interface ProjectAccess {
  id: string;
  name: string;
  slug: string;
  role: ProjectRole;
}

export interface ReviewQueueItem {
  investigation_id: string;
  project_id: string;
  title: string;
  status: InvestigationStatus;
  decision: 'PENDING' | 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED';
  created_at: string;
  updated_at: string;
}

export async function login(email: string, password: string): Promise<AuthSession> {
  const session = await request<AuthSession>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  setCsrfToken(session.csrf_token);
  return session;
}

export async function currentSession(): Promise<AuthSession> {
  const session = await request<AuthSession>('/auth/me');
  setCsrfToken(session.csrf_token);
  return session;
}

export async function logout(): Promise<void> {
  try {
    await request<void>('/auth/logout', { method: 'POST' });
  } finally {
    setCsrfToken(null);
  }
}

export const getReviewQueue = (projectId: string): Promise<ReviewQueueItem[]> =>
  request(`/projects/${projectId}/review-queue`);

export const submitReviewDecision = (
  investigationId: string,
  decision: 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED',
  notes: string,
) => request(`/investigations/${investigationId}/review`, {
  method: 'POST',
  body: JSON.stringify({ decision, notes }),
});

export const createProject = (name: string, slug: string): Promise<ProjectAccess> =>
  request('/projects', { method: 'POST', body: JSON.stringify({ name, slug }) });

export const createUser = (
  email: string,
  displayName: string,
  initialPassword: string,
) => request<{ id: string; email: string; display_name: string }>('/auth/users', {
  method: 'POST',
  body: JSON.stringify({ email, display_name: displayName, initial_password: initialPassword }),
});

export const addProjectMember = (projectId: string, email: string, role: ProjectRole) =>
  request<void>(`/projects/${projectId}/members`, {
    method: 'POST',
    body: JSON.stringify({ email, role }),
  });
