import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { request, ApiError, setCsrfToken } from '@/services/apiClient';

describe('apiClient', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn());
  });

  afterEach(() => {
    setCsrfToken(null);
    vi.unstubAllGlobals();
  });

  it('sends session cookies and CSRF proof on authenticated mutations', async () => {
    setCsrfToken('csrf-test-token');
    (fetch as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), { status: 200 })
    );

    await request('/projects', { method: 'POST', body: JSON.stringify({ name: 'X' }) });
    const [, options] = (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0];
    expect(options.credentials).toBe('include');
    expect(options.headers['X-CSRF-Token']).toBe('csrf-test-token');
  });

  it('parses JSON on success', async () => {
    const payload = { id: 'abc', status: 'PENDING' };
    (fetch as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(
      new Response(JSON.stringify(payload), { status: 200 })
    );

    const result = await request<typeof payload>('/investigations/abc');
    expect(result).toEqual(payload);
  });

  it('maps the error envelope to ApiError with code and details', async () => {
    const envelope = {
      error: {
        code: 'VALIDATION_ERROR',
        message: 'Request validation failed.',
        details: [{ field: 'title', issue: 'must not be empty' }],
      },
    };
    (fetch as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(
      new Response(JSON.stringify(envelope), { status: 400 })
    );

    try {
      await request('/investigations');
      expect.unreachable('should have thrown');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.code).toBe('VALIDATION_ERROR');
      expect(apiErr.status).toBe(400);
      expect(apiErr.details).toEqual([{ field: 'title', issue: 'must not be empty' }]);
    }
  });

  it('maps network failure to NETWORK_ERROR', async () => {
    (fetch as unknown as ReturnType<typeof vi.fn>).mockRejectedValue(new TypeError('offline'));

    try {
      await request('/investigations');
      expect.unreachable('should have thrown');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).code).toBe('NETWORK_ERROR');
    }
  });

  it('maps a non-envelope error body to INTERNAL_ERROR', async () => {
    (fetch as unknown as ReturnType<typeof vi.fn>).mockResolvedValue(
      new Response('<html>proxy error</html>', { status: 502 })
    );

    try {
      await request('/investigations');
      expect.unreachable('should have thrown');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      expect((err as ApiError).code).toBe('INTERNAL_ERROR');
      expect((err as ApiError).status).toBe(502);
    }
  });
});
