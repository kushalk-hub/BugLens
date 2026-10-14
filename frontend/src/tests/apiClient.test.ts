import { describe, it, expect, vi, beforeEach } from 'vitest';
import { request, ApiError } from '../services/apiClient';

// Mock global fetch
const mockFetch = vi.fn();
vi.stubGlobal('fetch', mockFetch);

beforeEach(() => {
  mockFetch.mockReset();
});

describe('apiClient.request', () => {
  it('parses JSON on success', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({ id: 'abc', status: 'PENDING' }),
    });

    const data = await request<{ id: string; status: string }>('/investigations');
    expect(data.id).toBe('abc');
    expect(data.status).toBe('PENDING');
  });

  it('returns undefined for 204', async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, status: 204 });
    const data = await request('/some/path');
    expect(data).toBeUndefined();
  });

  it('throws ApiError with code and details on error envelope', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: async () => ({
        error: {
          code: 'VALIDATION_ERROR',
          message: 'Invalid input',
          details: [{ field: 'title', issue: 'must not be empty' }],
        },
      }),
    });

    await expect(request('/investigations')).rejects.toMatchObject({
      code: 'VALIDATION_ERROR',
      message: 'Invalid input',
      status: 400,
      details: [{ field: 'title', issue: 'must not be empty' }],
    });
  });

  it('throws INTERNAL_ERROR on non-envelope error body', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 500,
      json: async () => ({ something: 'unexpected' }),
    });

    await expect(request('/investigations')).rejects.toMatchObject({
      code: 'INTERNAL_ERROR',
    });
  });

  it('throws NETWORK_ERROR on fetch failure', async () => {
    mockFetch.mockRejectedValueOnce(new TypeError('Failed to fetch'));

    await expect(request('/investigations')).rejects.toMatchObject({
      code: 'NETWORK_ERROR',
    });
  });

  it('ApiError is instance of Error', async () => {
    mockFetch.mockRejectedValueOnce(new TypeError('Network failure'));
    try {
      await request('/investigations');
    } catch (e) {
      expect(e).toBeInstanceOf(ApiError);
      expect(e).toBeInstanceOf(Error);
    }
  });
});
