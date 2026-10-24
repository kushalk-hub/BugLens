import { useEffect, useState } from 'react';
import { Network, AlertTriangle, ExternalLink } from 'lucide-react';

interface GraphViewProps {
  /** Full URL of the graphify.html artifact (agreed with backend, e.g. /api/v1/investigations/{id}/graphify) */
  src?: string | null;
  className?: string;
}

export function GraphView({ src, className }: GraphViewProps) {
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const [probed, setProbed] = useState(false);

  // Least-privilege probe: confirm the artifact actually answers with HTML
  // before mounting the iframe. A JSON error envelope means the backend
  // reported the graph as unavailable — never render the sandboxed frame.
  useEffect(() => {
    if (!src) return undefined;
    let cancelled = false;
    fetch(src, { credentials: 'include' })
      .then((res) => {
        if (cancelled) return;
        const contentType = res.headers.get('content-type') ?? '';
        if (res.ok && contentType.includes('text/html')) {
          setProbed(true);
        } else {
          setFailed(true);
        }
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [src]);

  if (!src) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border bg-bg-base px-4 py-10 text-center">
        <Network className="w-6 h-6 text-text-muted opacity-50" />
        <p className="text-sm text-text-muted">Repository graph not available for this investigation.</p>
        <p className="text-xs text-text-muted/70">Graphify did not produce an artifact, or the backend has not attached one yet.</p>
      </div>
    );
  }

  if (failed) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-red-900/40 bg-red-950/20 px-4 py-10 text-center" role="alert">
        <AlertTriangle className="w-6 h-6 text-red-400" />
        <p className="text-sm text-red-300">Repository graph unavailable.</p>
        <a
          href={src}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-1 text-xs text-text-muted hover:text-text-primary transition-colors"
        >
          <ExternalLink className="w-3 h-3" /> Open graph in a new tab
        </a>
      </div>
    );
  }

  if (!probed) {
    return (
      <div className={className}>
        <div className="flex items-center justify-center gap-2 rounded-lg border border-border bg-bg-base px-4 py-10 text-sm text-text-muted">
          <span className="inline-block w-4 h-4 rounded-full border-2 border-border-bright border-t-accent-green animate-spin" aria-hidden />
          Probing repository graph...
        </div>
      </div>
    );
  }

  return (
    <div className={className}>
      {!loaded && (
        <div className="flex items-center justify-center gap-2 rounded-lg border border-border bg-bg-base px-4 py-10 text-sm text-text-muted">
          <span className="inline-block w-4 h-4 rounded-full border-2 border-border-bright border-t-accent-green animate-spin" aria-hidden />
          Loading repository graph...
        </div>
      )}
      <iframe
        src={src}
        title="Repository graph"
        className="w-full rounded-lg border border-border bg-white"
        style={{ height: 480, display: loaded ? 'block' : 'none' }}
        onLoad={() => setLoaded(true)}
        onError={() => setFailed(true)}
        sandbox="allow-scripts"
      />
    </div>
  );
}
