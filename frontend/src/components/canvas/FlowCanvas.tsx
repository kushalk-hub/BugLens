import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { cn } from '@/lib/utils';
import { StatusPill } from '@/components/light/StatusPill';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import type { StageId, StageState } from '@/services/stageMapping';

interface FlowCanvasProps {
  stages: StageState[];
  selected: StageId | null;
  onSelect: (id: StageId) => void;
}

const LABELS: Record<StageId, string> = {
  submit: 'Submit Bug',
  retrieve: 'Retrieve History',
  localize: 'Localize Code',
  graph: 'Code Graph',
  plan: 'Plan Hypotheses',
  tests: 'Run Tests',
  report: 'Evidence Report',
};

const ORDER: StageId[] = ['submit', 'retrieve', 'localize', 'graph', 'plan', 'tests', 'report'];

/** Fixed Stitch node positions (code.html:229-343), spread across a 1720px artboard. */
const POSITIONS: Record<StageId, { x: number; y: number }> = {
  submit: { x: 30, y: 120 },
  retrieve: { x: 360, y: 270 },
  localize: { x: 680, y: 60 },
  graph: { x: 1000, y: 250 },
  plan: { x: 1310, y: 90 },
  tests: { x: 1560, y: 290 },
  report: { x: 1560, y: 30 },
};

/** SVG bezier connectors between consecutive stages (status-colored). */
const CONNECTOR_STATUS = (from: StageState, to: StageState): { stroke: string; dash?: string; width: number } => {
  if (from.status === 'RUNNING') return { stroke: '#e63b2e', dash: '8,6', width: 3.5 };
  if (from.status === 'DONE' && to.status === 'DONE') return { stroke: '#1a1a1a', width: 3 };
  if (from.status === 'DONE') return { stroke: '#1a1a1a', width: 3 };
  return { stroke: '#9e988f', dash: '5,5', width: 2 };
};

function bezierPath(a: { x: number; y: number }, b: { x: number; y: number }): string {
  const w = 200;
  return `M ${a.x + w} ${a.y} C ${a.x + w + 60} ${a.y}, ${b.x - 60} ${b.y}, ${b.x} ${b.y}`;
}

const NODE_W = 200;

/** Right-most node edge (tests/report at x=1560) plus breathing room. */
const CONTENT_W = 1560 + NODE_W + 30;

/**
 * Scale so a fixed-width artboard fits the visible container: shrink to fit,
 * never upscale past 100%, clamp at a still-readable 35% floor.
 */
export function fitScale(artboardWidth: number, containerWidth: number): number {
  if (containerWidth <= 0) return 1;
  return Math.max(Math.min(+(containerWidth / artboardWidth).toFixed(2), 1), 0.35);
}

export function FlowCanvas({ stages, selected, onSelect }: FlowCanvasProps) {
  const [scale, setScale] = useState(1);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const autoFitRef = useRef(true);
  const byId = useMemo(() => new Map(stages.map((s) => [s.id, s])), [stages]);

  const ordered = useMemo(
    () => ORDER.map((id) => byId.get(id)).filter((s): s is StageState => Boolean(s)),
    [byId]
  );

  /** Auto-fit runs on mount and container resize; manual zoom suspends it. */
  const fit = useCallback(() => {
    const el = containerRef.current;
    if (el) setScale(fitScale(CONTENT_W, el.clientWidth));
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(() => {
      if (autoFitRef.current) fit();
    });
    observer.observe(el);
    fit();
    return () => observer.disconnect();
  }, [fit]);

  const zoomIn = useCallback(() => {
    autoFitRef.current = false;
    setScale((s) => Math.min(+(s + 0.1).toFixed(2), 1.3));
  }, []);
  const zoomOut = useCallback(() => {
    autoFitRef.current = false;
    setScale((s) => Math.max(+(s - 0.1).toFixed(2), 0.35));
  }, []);
  const reset = useCallback(() => {
    autoFitRef.current = true;
    fit();
  }, [fit]);

  const pct = Math.round(scale * 100);

  return (
    <div className="relative">
      {/* Canvas */}
      <div ref={containerRef} className="dot-grid relative overflow-x-auto overflow-y-hidden border-2 border-black bg-white shadow-brutal">
        <div
          className="relative"
          style={{
            width: 1720,
            height: 560,
            transform: `scale(${scale})`,
            transformOrigin: 'left top',
          }}
        >
          {/* SVG connectors */}
          <svg className="pointer-events-none absolute inset-0" width={1720} height={560} aria-hidden>
            {ordered.slice(0, -1).map((stage, i) => {
              const next = ordered[i + 1];
              const a = POSITIONS[stage.id];
              const b = POSITIONS[next.id];
              const style = CONNECTOR_STATUS(stage, next);
              return (
                <g key={`e-${stage.id}-${next.id}`}>
                  <path
                    d={bezierPath(a, b)}
                    fill="none"
                    stroke={style.stroke}
                    strokeWidth={style.width}
                    strokeDasharray={style.dash}
                  />
                  {stage.status === 'RUNNING' && (
                    <circle cx={(a.x + NODE_W + b.x) / 2} cy={(a.y + b.y) / 2} r={4} fill="#ffcc00" stroke="#1a1a1a" strokeWidth={2} />
                  )}
                </g>
              );
            })}
          </svg>

          {/* Fixed nodes */}
          {ordered.map((stage) => {
            const pos = POSITIONS[stage.id];
            const isSelected = selected === stage.id;
            const isRunning = stage.status === 'RUNNING';
            const isDone = stage.status === 'DONE';
            const isPending = stage.status === 'PENDING' || stage.status === 'SKIPPED';
            return (
              <div
                key={stage.id}
                role="button"
                tabIndex={0}
                aria-selected={isSelected}
                aria-label={`${stage.label} — ${stage.status}`}
                onClick={() => onSelect(stage.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelect(stage.id);
                  }
                }}
                style={{ left: pos.x, top: pos.y, width: NODE_W }}
                className={cn(
                  'absolute cursor-pointer border-2 p-3.5 transition-all',
                  'focus:outline-none focus-visible:ring-4 focus-visible:ring-[#ffcc00]',
                  isDone && 'border-black bg-white shadow-brutal',
                  isRunning && 'border-black bg-white shadow-brutal-lg ring-2 ring-[#ffcc00]',
                  isPending && 'border-[#9e988f] bg-[#f2ede5] shadow-brutal-sm',
                  stage.status === 'FAILED' && 'border-black bg-[#ffdad6] shadow-brutal',
                  isSelected && 'ring-2 ring-[#1a1a1a]'
                )}
              >
                <div className="mb-2 flex items-center justify-between">
                  <span className={cn('font-mono text-[11px] font-bold tracking-wider', isRunning ? 'text-[#e63b2e]' : isPending ? 'text-[#555]' : 'text-[#1a1a1a]')}>
                    {ORDER.indexOf(stage.id) + 1} // {stage.id.toUpperCase()}
                  </span>
                  <StatusPill status={stage.status} />
                </div>
                <h3 className="mb-1 font-headline text-sm font-bold text-black">{LABELS[stage.id]}</h3>
                <p className="line-clamp-2 font-body text-xs text-[#555]">
                  {stage.detail ?? (isRunning ? 'Working…' : isPending ? 'Awaiting previous stage' : 'Completed.')}
                </p>
                <div className="mt-3 flex items-center justify-between border-t border-black/10 pt-2 font-mono text-xs font-semibold text-black">
                  <span>{isDone ? 'Finished' : isRunning ? 'Active' : 'Queued'}</span>
                  <MaterialIcon name="arrow_forward" className="text-[15px]" />
                </div>
              </div>
            );
          })}
        </div>

        {/* Zoom toolbar */}
        <div className="absolute bottom-6 left-6 z-20 flex items-center gap-1 border-2 border-black bg-white p-1 shadow-brutal">
          <button type="button" onClick={zoomIn} title="Zoom in" aria-label="Zoom in" className="p-1.5 font-bold transition-colors hover:bg-black/5">
            <MaterialIcon name="add" className="text-[18px]" />
          </button>
          <button type="button" onClick={zoomOut} title="Zoom out" aria-label="Zoom out" className="p-1.5 font-bold transition-colors hover:bg-black/5">
            <MaterialIcon name="remove" className="text-[18px]" />
          </button>
          <div className="mx-0.5 h-5 w-px bg-black" />
          <button type="button" onClick={reset} title="Fit to view (all stages)" aria-label="Reset zoom" className="px-2 py-1 font-mono text-xs font-bold transition-colors hover:bg-black/5">
            <MaterialIcon name="fit_screen" className="text-[16px]" /> {pct}%
          </button>
        </div>

        {/* Minimap */}
        <div className="absolute bottom-6 right-6 z-20 hidden w-44 border-2 border-black bg-white p-2 shadow-brutal lg:block">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-[#555]">Canvas map</span>
            <span className="h-2 w-2 border border-black bg-[#ffcc00]" />
          </div>
          <div className="relative h-20 border border-[#d0cbc3] bg-[#f2ede5]">
            {ordered.map((stage, i) => (
              <span
                key={stage.id}
                className={cn(
                  'absolute h-1.5 w-2',
                  stage.status === 'RUNNING' ? 'border border-black bg-[#e63b2e]' : stage.status === 'DONE' ? 'bg-black' : 'bg-[#9e988f]'
                )}
                style={{ left: 8 + i * 20, top: 6 + (i % 3) * 10 }}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
