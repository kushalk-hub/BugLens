import { useCallback, useMemo, useRef, useState } from 'react';
import { Minus, Plus, RotateCcw } from 'lucide-react';
import { EmptyState, LoadingState } from '@/components/ui';
import type { CodeLocation, GraphEdge, GraphNode, ImpactEdgeView, InteractiveGraphData } from '@/types';

interface Props {
  data: InteractiveGraphData;
  impactEdges: ImpactEdgeView[];
  affectedTests: string[];
  locations: CodeLocation[];
  loading?: boolean;
}

const NODE_W = 168;
const NODE_H = 34;
const COL_W = 220;
const ROW_H = 46;

function nodeKey(node: GraphNode): string {
  const file = node.file_path || node.source_file || '';
  const symbol = node.symbol || node.label || (typeof node.id === 'string' ? node.id : '');
  return `${file}::${symbol}`.toLowerCase();
}

function edgeEndpoints(edge: GraphEdge): [number | string | undefined, number | string | undefined] {
  return [edge.src ?? edge.source, edge.dst ?? edge.target];
}

function moduleOf(path: string): string {
  const clean = path.replace(/\\/g, '/').replace(/^\.\//, '');
  const parts = clean.split('/');
  if (parts.length <= 2) return clean || '(root)';
  return parts.slice(0, parts.length - 1).join('/');
}

function kindPalette(kind: string): { fill: string; stroke: string; tag: string } {
  const k = kind.toLowerCase();
  if (k.includes('file')) return { fill: '#ffffff', stroke: '#1a1a1a', tag: '#4f4f4f' };
  if (k.includes('class')) return { fill: '#fff6d6', stroke: '#8a6a00', tag: '#6b5100' };
  if (k.includes('func') || k.includes('method')) return { fill: '#e6f4ee', stroke: '#0f7a58', tag: '#0b5b43' };
  if (k.includes('module')) return { fill: '#eaf1ff', stroke: '#0055ff', tag: '#003aa3' };
  return { fill: '#f5f0e8', stroke: '#1a1a1a', tag: '#4f4f4f' };
}

export function InteractiveCodeGraph({ data, impactEdges, affectedTests, locations, loading = false }: Props) {
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [query, setQuery] = useState('');
  const [kindFilter, setKindFilter] = useState('all');
  const [depthFilter, setDepthFilter] = useState<'all' | 'direct' | 'transitive'>('all');
  const [affectedOnly, setAffectedOnly] = useState(false);
  const [view, setView] = useState<'nodes' | 'modules'>('nodes');
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const dragRef = useRef<{ startX: number; startY: number; originX: number; originY: number } | null>(null);

  const edges: GraphEdge[] = useMemo(() => data.edges ?? data.links ?? [], [data.edges, data.links]);
  const flaggedIds = useMemo(() => new Set((data.flagged ?? []).map(String)), [data.flagged]);

  const impactedKeys = useMemo(() => {
    const keys = new Set<string>();
    const depthByKey = new Map<string, number>();
    for (const edge of impactEdges) {
      for (const raw of [edge.src, edge.dst]) {
        const normalized = String(raw || '').toLowerCase();
        keys.add(normalized);
        depthByKey.set(normalized, Math.min(depthByKey.get(normalized) ?? 99, Number(edge.depth) || 1));
      }
    }
    for (const loc of locations) {
      keys.add(`${loc.file_path}::${loc.symbol ?? ''}`.toLowerCase());
      keys.add(String(loc.file_path || '').toLowerCase());
    }
    return { keys, depthByKey };
  }, [impactEdges, locations]);

  const isAffected = useCallback((node: GraphNode): boolean => {
    const key = nodeKey(node);
    const file = String(node.file_path || node.source_file || '').toLowerCase();
    const sym = String(node.symbol || node.label || '').toLowerCase();
    return (
      impactedKeys.keys.has(key) ||
      impactedKeys.keys.has(file) ||
      impactedKeys.keys.has(sym) ||
      impactedKeys.keys.has(`${file}::${sym}`)
    );
  }, [impactedKeys]);

  const nodeDepth = useCallback((node: GraphNode): number | null => {
    const candidates = [
      nodeKey(node),
      String(node.file_path || node.source_file || '').toLowerCase(),
      String(node.symbol || node.label || '').toLowerCase(),
    ];
    for (const c of candidates) {
      if (impactedKeys.depthByKey.has(c)) return impactedKeys.depthByKey.get(c) ?? null;
    }
    return isAffected(node) ? 1 : null;
  }, [impactedKeys, isAffected]);

  const layout = useMemo(() => {
    const byFile = new Map<string, GraphNode[]>();
    for (const node of data.nodes ?? []) {
      const file = node.file_path || node.source_file || '(unknown)';
      if (!byFile.has(file)) byFile.set(file, []);
      byFile.get(file)!.push(node);
    }
    const files = Array.from(byFile.keys()).sort();
    const positions = new Map<string, { x: number; y: number }>();
    files.forEach((file, col) => {
      (byFile.get(file) ?? []).forEach((node, row) => {
        positions.set(String(node.id), {
          x: Number.isFinite(node.x) ? Number(node.x) : 30 + col * COL_W,
          y: Number.isFinite(node.y) ? Number(node.y) : 30 + row * ROW_H,
        });
      });
    });
    const maxRows = Math.max(1, ...files.map((f) => (byFile.get(f) ?? []).length));
    return {
      positions,
      width: Math.max(760, 30 + files.length * COL_W + NODE_W),
      height: Math.max(320, 40 + maxRows * ROW_H),
      files,
      byFile,
    };
  }, [data.nodes]);

  const visibleNodes = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (data.nodes ?? []).filter((node) => {
      if (kindFilter !== 'all' && (node.kind || 'node') !== kindFilter) return false;
      if (affectedOnly && !isAffected(node)) return false;
      if (depthFilter === 'direct' && nodeDepth(node) !== 1) return false;
      if (depthFilter === 'transitive' && (nodeDepth(node) ?? 0) < 2) return false;
      if (q) {
        const hay = `${node.file_path ?? ''} ${node.source_file ?? ''} ${node.symbol ?? ''} ${node.label ?? ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [data.nodes, query, kindFilter, affectedOnly, depthFilter, isAffected, nodeDepth]);

  const visibleIds = useMemo(() => new Set(visibleNodes.map((n) => String(n.id))), [visibleNodes]);

  const nodeById = useMemo(() => {
    const map = new Map<string, GraphNode>();
    for (const node of data.nodes ?? []) map.set(String(node.id), node);
    return map;
  }, [data.nodes]);

  const visibleEdges = useMemo(
    () =>
      edges.filter((edge) => {
        const [s, t] = edgeEndpoints(edge);
        return s !== undefined && t !== undefined && visibleIds.has(String(s)) && visibleIds.has(String(t));
      }),
    [edges, visibleIds],
  );

  const modules = useMemo(() => {
    const counts = new Map<string, { incoming: number; outgoing: number; files: Set<string> }>();
    for (const node of data.nodes ?? []) {
      const mod = moduleOf(node.file_path || node.source_file || '');
      if (!counts.has(mod)) counts.set(mod, { incoming: 0, outgoing: 0, files: new Set() });
      counts.get(mod)!.files.add(node.file_path || node.source_file || '');
    }
    const importPairs: Array<{ from: string; to: string; kind: string }> = [];
    for (const edge of edges) {
      const kind = String(edge.kind || edge.type || 'edge');
      const [s, t] = edgeEndpoints(edge);
      const fromNode = s !== undefined ? nodeById.get(String(s)) : undefined;
      const toNode = t !== undefined ? nodeById.get(String(t)) : undefined;
      const from = moduleOf(fromNode?.file_path || fromNode?.source_file || '');
      const to = moduleOf(toNode?.file_path || toNode?.source_file || '');
      if (from && to && from !== to) {
        importPairs.push({ from, to, kind });
        if (counts.has(from)) counts.get(from)!.outgoing += 1;
        if (counts.has(to)) counts.get(to)!.incoming += 1;
      }
    }
    return { list: Array.from(counts.entries()).sort((a, b) => a[0].localeCompare(b[0])), importPairs };
  }, [data.nodes, edges, nodeById]);

  const selectedEdges = useMemo(() => {
    if (!selected) return { incoming: [], outgoing: [] };
    const id = String(selected.id);
    return {
      incoming: edges.filter((e) => String(edgeEndpoints(e)[1]) === id),
      outgoing: edges.filter((e) => String(edgeEndpoints(e)[0]) === id),
    };
  }, [selected, edges]);

  const selectedImpact = useMemo(() => {
    if (!selected) return [];
    const keys = [nodeKey(selected), String(selected.file_path || selected.source_file || '').toLowerCase(), String(selected.symbol || '').toLowerCase()];
    return impactEdges.filter((e) =>
      keys.some((k) => k && (String(e.src).toLowerCase().includes(k) || String(e.dst).toLowerCase().includes(k))),
    );
  }, [selected, impactEdges]);

  const affectedComponents = useMemo(() => {
    const byModule = new Map<string, { direct: number; transitive: number; tests: number }>();
    for (const edge of impactEdges) {
      const mod = moduleOf(String(edge.dst || edge.src || ''));
      const entry = byModule.get(mod) ?? { direct: 0, transitive: 0, tests: 0 };
      if (Number(edge.depth) > 1) entry.transitive += 1;
      else entry.direct += 1;
      byModule.set(mod, entry);
    }
    for (const test of affectedTests) {
      const mod = moduleOf(String(test));
      const entry = byModule.get(mod) ?? { direct: 0, transitive: 0, tests: 0 };
      entry.tests += 1;
      byModule.set(mod, entry);
    }
    return Array.from(byModule.entries()).sort((a, b) => a[0].localeCompare(b[0]));
  }, [impactEdges, affectedTests]);

  const onPointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if (e.target !== e.currentTarget && !(e.target as Element).closest('[data-graph-background]')) return;
    dragRef.current = { startX: e.clientX, startY: e.clientY, originX: pan.x, originY: pan.y };
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    setPan({ x: drag.originX + (e.clientX - drag.startX), y: drag.originY + (e.clientY - drag.startY) });
  };
  const onPointerUp = () => { dragRef.current = null; };
  const resetView = () => { setZoom(1); setPan({ x: 0, y: 0 }); };

  if (loading) return <LoadingState label="Loading code graph" rows={4} />;

  if (!(data.nodes ?? []).length) {
    return (
      <EmptyState
        icon="account_tree"
        title="No graph nodes in the artifact"
        body="Only observed Graphify relationships are displayed; no connections are invented."
      />
    );
  }

  const edgeKinds = Array.from(new Set(edges.map((e) => String(e.kind || e.type || 'edge')))).sort();
  const nodeKinds = Array.from(new Set((data.nodes ?? []).map((n) => String(n.kind || 'node')))).sort();

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 border border-border-subtle bg-bg-elevated/40 p-2.5 text-xs">
        <div className="flex gap-1">
          <button
            type="button"
            onClick={() => setView('nodes')}
            aria-pressed={view === 'nodes'}
            className={`border-2 border-black px-2.5 py-1 font-headline text-xs font-bold ${view === 'nodes' ? 'bg-accent-yellow text-ink' : 'bg-white hover:bg-bg-hover'}`}
          >
            Nodes &amp; edges
          </button>
          <button
            type="button"
            onClick={() => setView('modules')}
            aria-pressed={view === 'modules'}
            className={`border-2 border-black px-2.5 py-1 font-headline text-xs font-bold ${view === 'modules' ? 'bg-accent-yellow text-ink' : 'bg-white hover:bg-bg-hover'}`}
          >
            Module dependencies
          </button>
        </div>
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search symbol or file…"
          aria-label="Search graph nodes"
          className="bl-input min-w-[160px] flex-1 py-1 font-mono text-[11px]"
        />
        <select
          aria-label="Filter node kind"
          value={kindFilter}
          onChange={(e) => setKindFilter(e.target.value)}
          className="bl-input w-auto py-1 font-mono text-[11px]"
        >
          <option value="all">All kinds</option>
          {nodeKinds.map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
        <select
          aria-label="Filter dependency depth"
          value={depthFilter}
          onChange={(e) => setDepthFilter(e.target.value as typeof depthFilter)}
          className="bl-input w-auto py-1 font-mono text-[11px]"
        >
          <option value="all">All depths</option>
          <option value="direct">Direct (depth 1)</option>
          <option value="transitive">Transitive (2+)</option>
        </select>
        <label className="flex items-center gap-1.5 font-mono text-[11px] text-ink-secondary">
          <input type="checkbox" checked={affectedOnly} onChange={(e) => setAffectedOnly(e.target.checked)} />
          Affected only
        </label>
        <span className="font-mono text-[10px] text-ink-muted">
          {visibleNodes.length}/{data.nodes.length} nodes · {visibleEdges.length}/{edges.length} edges
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-3 font-mono text-[10px] text-ink-muted">
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#8a6a00] bg-[#fff6d6]" /> flagged</span>
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#0055ff] bg-[#eaf1ff]" /> direct impact (depth 1)</span>
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#b83227] bg-[#fbeceb]" /> transitive (2+)</span>
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#0f7a58] bg-[#e6f4ee]" /> function</span>
        <span>Edge types observed: {edgeKinds.join(', ') || 'none'} (defines/imports are structural, not call proof)</span>
      </div>

      {view === 'nodes' ? (
        <div className="relative border border-border-subtle bg-white">
          <div className="flex items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated/40 px-2.5 py-1.5">
            <span className="font-mono text-[10px] text-ink-muted">Drag canvas to pan · click a node to inspect</span>
            <div className="flex items-center gap-1">
              <button type="button" onClick={() => setZoom((z) => Math.max(0.5, Number((z - 0.15).toFixed(2))))} aria-label="Zoom out" className="flex h-6 w-6 items-center justify-center border border-black bg-white hover:bg-accent-yellow-soft"><Minus className="h-3 w-3" /></button>
              <span className="min-w-10 text-center font-mono text-[10px] text-ink">{Math.round(zoom * 100)}%</span>
              <button type="button" onClick={() => setZoom((z) => Math.min(2, Number((z + 0.15).toFixed(2))))} aria-label="Zoom in" className="flex h-6 w-6 items-center justify-center border border-black bg-white hover:bg-accent-yellow-soft"><Plus className="h-3 w-3" /></button>
              <button type="button" onClick={resetView} aria-label="Reset graph view" className="flex h-6 w-6 items-center justify-center border border-black bg-white hover:bg-accent-yellow-soft"><RotateCcw className="h-3 w-3" /></button>
            </div>
          </div>
          <div role="region" aria-label="Interactive graph canvas" tabIndex={0} className="overflow-auto max-h-[560px] bl-scroll dot-grid-sm">
            <svg
              width={layout.width}
              height={layout.height}
              role="group"
              aria-label="Interactive code dependency graph"
              onPointerDown={onPointerDown}
              onPointerMove={onPointerMove}
              onPointerUp={onPointerUp}
              onPointerCancel={onPointerUp}
              style={{ touchAction: 'none', cursor: dragRef.current ? 'grabbing' : 'grab' }}
            >
              <rect data-graph-background width={layout.width} height={layout.height} fill="transparent" />
              <defs>
                <marker id="buglens-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
                  <path d="M0,0 L8,4 L0,8 z" fill="#5f5f5f" />
                </marker>
              </defs>
              <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
                {visibleEdges.map((edge, idx) => {
                  const [s, t] = edgeEndpoints(edge);
                  const a = layout.positions.get(String(s));
                  const b = layout.positions.get(String(t));
                  if (!a || !b) return null;
                  return (
                    <line
                      key={String(edge.id ?? idx)}
                      x1={a.x + NODE_W}
                      y1={a.y + NODE_H / 2}
                      x2={b.x}
                      y2={b.y + NODE_H / 2}
                      stroke="#8a857d"
                      strokeWidth="1.2"
                      markerEnd="url(#buglens-arrow)"
                    />
                  );
                })}
                {visibleNodes.map((node) => {
                  const pos = layout.positions.get(String(node.id)) ?? { x: 20, y: 20 };
                  const depth = nodeDepth(node);
                  const isFlagged = flaggedIds.has(String(node.id));
                  const isSelected = selected && String(selected.id) === String(node.id);
                  const kind = String(node.kind || 'node');
                  const palette = kindPalette(kind);
                  const fill = isSelected
                    ? '#1a1a1a'
                    : depth === 1
                      ? '#eaf1ff'
                      : depth !== null
                        ? '#fbeceb'
                        : isFlagged
                          ? '#fff6d6'
                          : palette.fill;
                  const stroke = isSelected ? '#0055ff' : depth === 1 ? '#0055ff' : depth !== null ? '#b83227' : isFlagged ? '#8a6a00' : palette.stroke;
                  const label = String(node.symbol || node.label || node.file_path || node.id).slice(0, 24);
                  return (
                    <g
                      key={String(node.id)}
                      transform={`translate(${pos.x}, ${pos.y})`}
                      onClick={() => setSelected(node)}
                      style={{ cursor: 'pointer' }}
                      role="button"
                      tabIndex={0}
                      aria-label={`${label} (${kind})`}
                      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setSelected(node); } }}
                    >
                      <rect width={NODE_W} height={NODE_H} fill={fill} stroke={stroke} strokeWidth={isSelected ? 3 : 1.5} />
                      <text x="8" y="14" fontSize="10" fontWeight="bold" fontFamily="monospace" fill={isSelected ? '#ffffff' : '#1a1a1a'}>{label}</text>
                      <text x="8" y="27" fontSize="8" fontFamily="monospace" fill={isSelected ? '#e8e3da' : palette.tag}>
                        {kind}{depth !== null ? ` · depth=${depth}` : ''}{isFlagged ? ' · flagged' : ''}
                      </text>
                    </g>
                  );
                })}
              </g>
            </svg>
          </div>

          {/* Minimap / navigation overview */}
          <div className="flex items-center gap-3 border-t border-border-subtle bg-bg-elevated/40 px-3 py-2">
            <span className="bl-label shrink-0">Overview</span>
            <svg
              width={Math.min(240, layout.width / 4)}
              height={Math.min(64, layout.height / 6)}
              viewBox={`0 0 ${layout.width} ${layout.height}`}
              className="border border-border-subtle bg-white"
              role="img"
              aria-label="Graph minimap overview"
            >
              {visibleNodes.map((node) => {
                const pos = layout.positions.get(String(node.id));
                if (!pos) return null;
                const depth = nodeDepth(node);
                return (
                  <rect
                    key={String(node.id)}
                    x={pos.x}
                    y={pos.y}
                    width={NODE_W}
                    height={NODE_H}
                    fill={depth === 1 ? '#0055ff' : depth !== null ? '#b83227' : flaggedIds.has(String(node.id)) ? '#d9b84a' : '#c9c3b9'}
                  />
                );
              })}
            </svg>
            <button type="button" onClick={resetView} className="font-mono text-[10px] font-bold text-accent-green hover:underline">
              Reset view
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2 border border-border-subtle bg-white p-3">
          <div className="font-mono text-[10px] text-ink-muted">
            Modules grouped from observed graph file nodes; arrows below are observed edges between distinct modules.
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {modules.list.map(([mod, info]) => (
              <div key={mod} className="border border-border-subtle bg-bg-elevated/40 p-2 text-[11px]">
                <div className="break-all font-mono font-bold text-ink">{mod}</div>
                <div className="mt-1 font-mono text-[10px] text-ink-muted">
                  {info.files.size} file(s) · out={info.outgoing} · in={info.incoming}
                </div>
              </div>
            ))}
          </div>
          {modules.importPairs.length > 0 && (
            <div role="region" aria-label="Observed cross-module edges" tabIndex={0} className="max-h-56 overflow-auto border-t border-border-subtle pt-2 bl-scroll">
              <div className="mb-1 bl-label">Observed cross-module edges</div>
              {modules.importPairs.slice(0, 60).map((p, i) => (
                <div key={i} className="font-mono text-[10px] text-ink-secondary">
                  {p.from} → {p.to} <span className="text-ink-muted">[{p.kind}]</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid gap-3 lg:grid-cols-2">
        <section className="border border-border-subtle bg-white p-3">
          <div className="bl-label">Selected node</div>
          {selected ? (
            <div className="mt-2 space-y-2 text-[11px]">
              <div className="break-all font-mono font-bold text-ink">{selected.file_path || selected.source_file || '(unknown file)'}</div>
              <div className="font-mono text-ink-muted">
                {selected.symbol || selected.label || String(selected.id)} · {selected.kind || 'node'}
                {selected.start_line ? ` · lines ${selected.start_line}-${selected.end_line ?? selected.start_line}` : ''}
              </div>
              <div>
                <div className="bl-label">Outgoing ({selectedEdges.outgoing.length})</div>
                {selectedEdges.outgoing.slice(0, 12).map((e, i) => (
                  <div key={i} className="font-mono text-[10px] text-ink-secondary">
                    → {nodeById.get(String(edgeEndpoints(e)[1]))?.symbol || String(edgeEndpoints(e)[1])} [{e.kind || e.type || 'edge'}]
                  </div>
                ))}
                {!selectedEdges.outgoing.length && <div className="text-[10px] text-ink-muted">None observed</div>}
              </div>
              <div>
                <div className="bl-label">Incoming ({selectedEdges.incoming.length})</div>
                {selectedEdges.incoming.slice(0, 12).map((e, i) => (
                  <div key={i} className="font-mono text-[10px] text-ink-secondary">
                    ← {nodeById.get(String(edgeEndpoints(e)[0]))?.symbol || String(edgeEndpoints(e)[0])} [{e.kind || e.type || 'edge'}]
                  </div>
                ))}
                {!selectedEdges.incoming.length && <div className="text-[10px] text-ink-muted">None observed</div>}
              </div>
              {selectedImpact.length > 0 && (
                <div className="border-l-4 border-l-accent-green bg-accent-green-soft px-2 py-1 font-mono text-[10px] text-[#0b5b43]">
                  Impact matches: {selectedImpact.length} observed edge(s), depths {Array.from(new Set(selectedImpact.map((e) => e.depth))).join(', ')}
                </div>
              )}
            </div>
          ) : <p className="mt-2 text-xs text-ink-muted">Select any node to inspect its observed relationships and impact depth.</p>}
        </section>

        <section className="border border-border-subtle bg-white p-3">
          <div className="bl-label">Potentially affected components</div>
          <div role="region" aria-label="Potentially affected components list" tabIndex={0} className="mt-2 max-h-72 space-y-1.5 overflow-auto bl-scroll">
            {affectedComponents.map(([mod, counts]) => (
              <div key={mod} className="border border-border-subtle bg-bg-elevated/40 p-2 font-mono text-[10px]">
                <div className="break-all font-bold text-ink">{mod}</div>
                <div className="text-ink-muted">direct={counts.direct} · transitive={counts.transitive} · affected_tests={counts.tests}</div>
              </div>
            ))}
            {!affectedComponents.length && <p className="text-xs text-ink-muted">No impact edges were produced for this investigation.</p>}
          </div>
          <p className="mt-2 font-mono text-[10px] text-ink-muted">
            Derived from observed impact edges (candidate patch files when available, otherwise localized code).
          </p>
        </section>
      </div>
    </div>
  );
}
