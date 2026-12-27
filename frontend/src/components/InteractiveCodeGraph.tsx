import { useMemo, useState } from 'react';
import type { GraphEdge, GraphNode, ImpactEdgeView, InteractiveGraphData } from '@/types';
import type { CodeLocation } from '@/types';

interface Props {
  data: InteractiveGraphData;
  impactEdges: ImpactEdgeView[];
  affectedTests: string[];
  locations: CodeLocation[];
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

export function InteractiveCodeGraph({ data, impactEdges, affectedTests, locations }: Props) {
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [query, setQuery] = useState('');
  const [kindFilter, setKindFilter] = useState('all');
  const [depthFilter, setDepthFilter] = useState<'all' | 'direct' | 'transitive'>('all');
  const [affectedOnly, setAffectedOnly] = useState(false);
  const [view, setView] = useState<'nodes' | 'modules'>('nodes');

  const edges: GraphEdge[] = data.edges ?? data.links ?? [];
  const flaggedIds = new Set((data.flagged ?? []).map(String));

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

  const isAffected = (node: GraphNode): boolean => {
    const key = nodeKey(node);
    const file = String(node.file_path || node.source_file || '').toLowerCase();
    const sym = String(node.symbol || node.label || '').toLowerCase();
    return (
      impactedKeys.keys.has(key) ||
      impactedKeys.keys.has(file) ||
      impactedKeys.keys.has(sym) ||
      impactedKeys.keys.has(`${file}::${sym}`)
    );
  };

  const nodeDepth = (node: GraphNode): number | null => {
    const candidates = [
      nodeKey(node),
      String(node.file_path || node.source_file || '').toLowerCase(),
      String(node.symbol || node.label || '').toLowerCase(),
    ];
    for (const c of candidates) {
      if (impactedKeys.depthByKey.has(c)) return impactedKeys.depthByKey.get(c) ?? null;
    }
    return isAffected(node) ? 1 : null;
  };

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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data.nodes, query, kindFilter, affectedOnly, depthFilter, impactedKeys]);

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

  if (!(data.nodes ?? []).length) {
    return (
      <div className="border-2 border-black bg-[#f5f0e8] p-6 text-xs text-[#555]">
        No graph nodes were present in the artifact. Only observed data is displayed.
      </div>
    );
  }

  const edgeKinds = Array.from(new Set(edges.map((e) => String(e.kind || e.type || 'edge')))).sort();
  const nodeKinds = Array.from(new Set((data.nodes ?? []).map((n) => String(n.kind || 'node')))).sort();

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 border-2 border-black bg-[#f5f0e8] p-3 text-xs">
        <div className="flex gap-1">
          <button
            type="button"
            onClick={() => setView('nodes')}
            className={`border-2 border-black px-2.5 py-1 font-bold ${view === 'nodes' ? 'bg-[#ffcc00]' : 'bg-white'}`}
          >
            Nodes &amp; edges
          </button>
          <button
            type="button"
            onClick={() => setView('modules')}
            className={`border-2 border-black px-2.5 py-1 font-bold ${view === 'modules' ? 'bg-[#ffcc00]' : 'bg-white'}`}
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
          className="min-w-[180px] flex-1 border-2 border-black bg-white px-2 py-1 font-mono text-[11px]"
        />
        <select
          aria-label="Filter node kind"
          value={kindFilter}
          onChange={(e) => setKindFilter(e.target.value)}
          className="border-2 border-black bg-white px-2 py-1 font-mono text-[11px]"
        >
          <option value="all">All kinds</option>
          {nodeKinds.map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
        <select
          aria-label="Filter dependency depth"
          value={depthFilter}
          onChange={(e) => setDepthFilter(e.target.value as typeof depthFilter)}
          className="border-2 border-black bg-white px-2 py-1 font-mono text-[11px]"
        >
          <option value="all">All depths</option>
          <option value="direct">Direct (depth 1)</option>
          <option value="transitive">Transitive (2+)</option>
        </select>
        <label className="flex items-center gap-1.5 font-mono text-[11px]">
          <input type="checkbox" checked={affectedOnly} onChange={(e) => setAffectedOnly(e.target.checked)} />
          Affected only
        </label>
        <span className="font-mono text-[10px] text-[#555]">
          {visibleNodes.length}/{data.nodes.length} nodes · {visibleEdges.length}/{edges.length} edges
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] text-[#444]">
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-black bg-[#ffcc00]" /> flagged</span>
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#0055ff] bg-[#dbe7ff]" /> direct impact (depth 1)</span>
        <span className="inline-flex items-center gap-1"><i className="h-3 w-3 border-2 border-[#b3261e] bg-[#fdeceb]" /> transitive (2+)</span>
        <span>Edge types observed: {edgeKinds.join(', ') || 'none'} (defines/imports are structural, not call proof)</span>
      </div>

      {view === 'nodes' ? (
        <div className="overflow-auto border-2 border-black bg-white">
          <svg width={layout.width} height={layout.height} role="img" aria-label="Interactive code dependency graph">
            <defs>
              <marker id="buglens-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
                <path d="M0,0 L8,4 L0,8 z" fill="#555" />
              </marker>
            </defs>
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
                  stroke="#777"
                  strokeWidth="1"
                  markerEnd="url(#buglens-arrow)"
                />
              );
            })}
            {visibleNodes.map((node) => {
              const pos = layout.positions.get(String(node.id)) ?? { x: 20, y: 20 };
              const depth = nodeDepth(node);
              const isFlagged = flaggedIds.has(String(node.id));
              const isSelected = selected && String(selected.id) === String(node.id);
              const fill = isSelected
                ? '#0055ff'
                : depth === 1
                  ? '#dbe7ff'
                  : depth !== null
                    ? '#fdeceb'
                    : isFlagged
                      ? '#ffcc00'
                      : '#f5f0e8';
              const stroke = isSelected ? '#0055ff' : depth !== null ? (depth === 1 ? '#0055ff' : '#b3261e') : '#000';
              const label = String(node.symbol || node.label || node.file_path || node.id).slice(0, 24);
              return (
                <g
                  key={String(node.id)}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  onClick={() => setSelected(node)}
                  style={{ cursor: 'pointer' }}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') setSelected(node); }}
                >
                  <rect width={NODE_W} height={NODE_H} fill={fill} stroke={stroke} strokeWidth={isSelected ? 3 : 1.5} />
                  <text x="8" y="14" fontSize="10" fontWeight="bold" fontFamily="monospace" fill="#000">{label}</text>
                  <text x="8" y="27" fontSize="8" fontFamily="monospace" fill="#444">
                    {(node.kind || 'node')}{depth !== null ? ` · depth=${depth}` : ''}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      ) : (
        <div className="space-y-2 border-2 border-black bg-white p-3">
          <div className="font-mono text-[10px] text-[#555]">
            Modules grouped from observed graph file nodes; arrows below are observed edges between distinct modules.
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {modules.list.map(([mod, info]) => (
              <div key={mod} className="border-2 border-black bg-[#f5f0e8] p-2 text-[11px]">
                <div className="break-all font-mono font-bold">{mod}</div>
                <div className="mt-1 font-mono text-[10px] text-[#555]">
                  {info.files.size} file(s) · out={info.outgoing} · in={info.incoming}
                </div>
              </div>
            ))}
          </div>
          {modules.importPairs.length > 0 && (
            <div className="max-h-56 overflow-auto border-t-2 border-black pt-2">
              <div className="mb-1 font-headline text-xs font-bold">Observed cross-module edges</div>
              {modules.importPairs.slice(0, 60).map((p, i) => (
                <div key={i} className="font-mono text-[10px]">
                  {p.from} → {p.to} <span className="text-[#666]">[{p.kind}]</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid gap-3 lg:grid-cols-2">
        <section className="border-2 border-black bg-white p-3">
          <div className="font-headline text-xs font-bold">Selected node</div>
          {selected ? (
            <div className="mt-2 space-y-2 text-[11px]">
              <div className="break-all font-mono font-bold">{selected.file_path || selected.source_file || '(unknown file)'}</div>
              <div className="font-mono text-[#555]">
                {selected.symbol || selected.label || String(selected.id)} · {selected.kind || 'node'}
                {selected.start_line ? ` · lines ${selected.start_line}-${selected.end_line ?? selected.start_line}` : ''}
              </div>
              <div>
                <div className="font-mono text-[10px] font-bold uppercase text-[#666]">Outgoing ({selectedEdges.outgoing.length})</div>
                {selectedEdges.outgoing.slice(0, 12).map((e, i) => (
                  <div key={i} className="font-mono text-[10px]">
                    → {nodeById.get(String(edgeEndpoints(e)[1]))?.symbol || String(edgeEndpoints(e)[1])} [{e.kind || e.type || 'edge'}]
                  </div>
                ))}
                {!selectedEdges.outgoing.length && <div className="text-[10px] text-[#666]">None observed</div>}
              </div>
              <div>
                <div className="font-mono text-[10px] font-bold uppercase text-[#666]">Incoming ({selectedEdges.incoming.length})</div>
                {selectedEdges.incoming.slice(0, 12).map((e, i) => (
                  <div key={i} className="font-mono text-[10px]">
                    ← {nodeById.get(String(edgeEndpoints(e)[0]))?.symbol || String(edgeEndpoints(e)[0])} [{e.kind || e.type || 'edge'}]
                  </div>
                ))}
                {!selectedEdges.incoming.length && <div className="text-[10px] text-[#666]">None observed</div>}
              </div>
              {selectedImpact.length > 0 && (
                <div className="border-l-4 border-[#0055ff] bg-[#dbe7ff] px-2 py-1 font-mono text-[10px]">
                  Impact matches: {selectedImpact.length} observed edge(s), depths {Array.from(new Set(selectedImpact.map((e) => e.depth))).join(', ')}
                </div>
              )}
            </div>
          ) : <p className="mt-2 text-xs text-[#555]">Select any node to inspect its observed relationships and impact depth.</p>}
        </section>

        <section className="border-2 border-black bg-white p-3">
          <div className="font-headline text-xs font-bold">Potentially affected components</div>
          <div className="mt-2 max-h-72 space-y-1.5 overflow-auto">
            {affectedComponents.map(([mod, counts]) => (
              <div key={mod} className="border border-black bg-[#f5f0e8] p-2 font-mono text-[10px]">
                <div className="break-all font-bold">{mod}</div>
                <div className="text-[#555]">direct={counts.direct} · transitive={counts.transitive} · affected_tests={counts.tests}</div>
              </div>
            ))}
            {!affectedComponents.length && <p className="text-xs text-[#555]">No impact edges were produced for this investigation.</p>}
          </div>
          <p className="mt-2 font-mono text-[10px] text-[#666]">
            Derived from observed impact edges (candidate patch files when available, otherwise localized code).
          </p>
        </section>
      </div>
    </div>
  );
}
