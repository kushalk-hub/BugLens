export const BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';

export const MOCK_DELAY_MS = Number(import.meta.env.VITE_MOCK_DELAY_MS ?? '1500');

let csrfToken: string | null = null;
export function setCsrfToken(value: string | null): void { csrfToken = value; }

export interface ApiErrorDetail {
  field?: string | null;
  issue: string;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly details: ApiErrorDetail[];

  constructor(code: string, message: string, status: number, details: ApiErrorDetail[] = []) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

interface ErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: ApiErrorDetail[];
  };
}

function isErrorEnvelope(body: unknown): body is ErrorEnvelope {
  return (
    typeof body === 'object' &&
    body !== null &&
    'error' in body &&
    typeof (body as ErrorEnvelope).error === 'object'
  );
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  // When VITE_MOCKED=true, simulate network latency for realistic loading states
  if (import.meta.env.VITE_MOCKED === 'true') {
    await new Promise((resolve) => setTimeout(resolve, MOCK_DELAY_MS));
  }

  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...init,
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        ...(init?.method && !['GET','HEAD','OPTIONS'].includes(init.method.toUpperCase()) && csrfToken ? {'X-CSRF-Token': csrfToken} : {}),
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError('NETWORK_ERROR', 'Could not reach the server', 0);
  }

  if (res.ok) {
    if (res.status === 204) return undefined as T;
    return res.json() as Promise<T>;
  }

  let body: unknown;
  try {
    body = await res.json();
  } catch {
    throw new ApiError('INTERNAL_ERROR', 'Unexpected error from server', res.status);
  }

  if (isErrorEnvelope(body)) {
    const { code, message, details = [] } = body.error;
    throw new ApiError(code, message, res.status, details);
  }

  throw new ApiError('INTERNAL_ERROR', 'Unexpected error from server', res.status);
}
