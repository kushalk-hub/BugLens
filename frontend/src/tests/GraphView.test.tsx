import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { GraphView } from '@/components/GraphView';

function htmlResponse() {
  return new Response('<html></html>', {
    status: 200,
    headers: { 'content-type': 'text/html' },
  });
}

function jsonResponse() {
  return new Response(JSON.stringify({ error: { code: 'SANDBOX_ERROR', message: 'nope' } }), {
    status: 503,
    headers: { 'content-type': 'application/json' },
  });
}

describe('GraphView', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn());
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('renders iframe only after a successful html probe, least-privilege sandbox', async () => {
    vi.mocked(fetch).mockResolvedValue(htmlResponse());
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => {
      expect(screen.getByTitle('Repository graph')).toBeTruthy();
    });
    const iframe = screen.getByTitle('Repository graph') as HTMLIFrameElement;
    expect(iframe.getAttribute('src')).toBe('http://x/graphify');
    expect(iframe.getAttribute('sandbox')).toBe('allow-scripts');
  });

  it('shows unavailable state for json error bodies and never assigns the url', async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse());
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => {
      expect(screen.getByText(/unavailable/i)).toBeTruthy();
    });
    expect(screen.queryByTitle('Repository graph')).toBeNull();
  });

  it('retry re-probes after failure', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse()).mockResolvedValueOnce(htmlResponse());
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /retry/i })).toBeTruthy();
    });
    fireEvent.click(screen.getByRole('button', { name: /retry/i }));
    await waitFor(() => {
      expect(screen.getByTitle('Repository graph')).toBeTruthy();
    });
    expect(vi.mocked(fetch)).toHaveBeenCalledTimes(2);
  });

  it('states who renders the page and what it needs', async () => {
    vi.mocked(fetch).mockResolvedValue(htmlResponse());
    render(<GraphView src="http://x/graphify" />);
    await waitFor(() => {
      expect(screen.getByText(/Graphify-Labs/)).toBeTruthy();
    });
    expect(screen.getByText(/unpkg\.com/)).toBeTruthy();
    expect(screen.getByText(/internet access/)).toBeTruthy();
  });
});
