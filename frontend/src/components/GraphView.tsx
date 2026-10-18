import { useCallback, useEffect, useRef, useState } from 'react';
import { Network, AlertTriangle, RotateCcw } from 'lucide-react';
import { cn } from '@/lib/utils';

interface GraphViewProps {
  /** Full URL of the graphify.html artifact (e.g. /api/v1/investigations/{id}/graphify) */
  src?: string | null;
  className?: string;
  /** Probe timeout ms; aligned with 120s server cap + margin (handover §3). */
  probeTimeoutMs?: number;
}

type ProbeState = 'idle' | 'probing' | 'ready' | 'unavailable';

/** Stated next to the frame: the real Graphify-Labs page is not self-contained. */
const CAVEAT =
  'This page is rendered by Graphify-Labs and loads its layout engine from unpkg.com; it needs internet access.';

export function GraphView({ src, className, probeTimeoutMs = 150_000 }: GraphViewProps) {
  const [loaded, setLoaded] = useState(false);
  const [probe, setProbe] = useState<ProbeState>(src ? 'probing' : 'idle');
  const [attempt, setAttempt] = useState(0);
  const abortRef = useRef<AbortController | null>(null);

  const runProbe = useCallback(async () => {
    if (!src) {
      setProbe('idle');
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const timer = setTimeout(() => controller.abort(), probeTimeoutMs);
    setProbe('probing');
    try {
      const res = await fetch(src, { signal: controller.signal });
      const contentType = res.headers.get('content-type') ?? '';
      if (res.ok && contentType.includes('text/html')) {
        setProbe('ready');
      } else {
        setProbe('unavailable');
      }
    } catch {
      setProbe('unavailable');
    } finally {
      clearTimeout(timer);
    }
  }, [src, probeTimeoutMs]);

  useEffect(() => {
    setLoaded(false);
    void runProbe();
    return () => {
      abortRef.current?.abort();
    };
  }, [runProbe, attempt]);

  if (!src) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 border-2 border-dashed border-black/30 bg-[#f5f0e8] px-4 py-10 text-center">
        <Network className="h-6 w-6 text-[#555] opacity-50" />
        <p className="font-body text-sm text-[#555]">Repository graph not available for this investigation.</p>
        <p className="font-body text-xs text-[#555]/80">
          Graphify did not produce an artifact, or the backend has not attached one yet.
        </p>
      </div>
    );
  }

  if (probe === 'unavailable') {
    return (
      <div className="flex flex-col items-center justify-center gap-2 border-2 border-black bg-[#fff4d6] px-4 py-10 text-center shadow-brutal-sm" role="alert">
        <AlertTriangle className="h-6 w-6 text-[#b45309]" />
        <p className="font-body text-sm text-[#7c2d12]">Repository graph unavailable.</p>
        <p className="font-body text-xs text-[#555]">
          Graphify did not return viewable HTML for this investigation. The report below is complete as returned.
        </p>
        <button
          type="button"
          onClick={() => setAttempt((a) => a + 1)}
          className="mt-1 flex items-center gap-1 border-2 border-black bg-white px-2.5 py-1 font-mono text-xs font-bold text-black shadow-brutal-sm transition-all hover:bg-[#ffcc00] active:translate-x-[1px] active:translate-y-[1px]"
        >
          <RotateCcw className="h-3 w-3" /> Retry
        </button>
      </div>
    );
  }

  if (probe !== 'ready') {
    return (
      <div className="flex items-center justify-center gap-2 border-2 border-black bg-[#faf9f5] px-4 py-10 font-body text-sm text-[#555]">
        <span
          className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-black border-t-transparent"
          aria-hidden
        />
        Loading repository graph…
      </div>
    );
  }

  return (
    <div className={cn('flex w-full flex-col gap-2', className)}>
      {!loaded && (
        <div className="flex items-center justify-center gap-2 border-2 border-black bg-[#faf9f5] px-4 py-10 font-body text-sm text-[#555]">
          <span
            className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-black border-t-transparent"
            aria-hidden
          />
          Loading repository graph…
        </div>
      )}
      <iframe
        src={src}
        title="Repository graph"
        className="w-full border-2 border-black bg-white shadow-brutal-sm"
        style={{ height: 560, display: loaded ? 'block' : 'none' }}
        onLoad={() => setLoaded(true)}
        // Least privilege: the artifact is third-party HTML. It may run scripts
        // (it is an interactive graph) but must not navigate, submit forms, or
        // open popups.
        sandbox="allow-scripts"
      />
      <p className="px-1 font-body text-[11px] leading-snug text-[#555]">{CAVEAT}</p>
    </div>
  );
}
