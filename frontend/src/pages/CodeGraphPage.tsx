import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  Panel,
  useNodesState,
  useEdgesState,
  Node,
  Edge,
  BackgroundVariant,
  MarkerType,
  Handle,
  Position,
  NodeProps,
  ReactFlowInstance,
} from 'reactflow';
import 'reactflow/dist/style.css';
import {
  Bug,
  FileCode2,
  GitCommit,
  FlaskConical,
  GitPullRequest,
  FunctionSquare,
  Search,
  ZoomIn,
  ZoomOut,
  Maximize2,
  X,
  Info,
} from 'lucide-react';
import { cn } from '@/lib/utils';

// ── Node Types ──────────────────────────────────────────────────────────────
type NodeType = 'bug' | 'file' | 'function' | 'test' | 'commit' | 'pr';

interface NodeData {
  label: string;
  type: NodeType;
  meta?: string;
  severity?: string;
  status?: string;
}

const nodeTypeConfig: Record<NodeType, { color: string; bg: string; border: string; icon: React.ReactNode }> = {
  bug: { color: 'text-severity-high', bg: 'bg-severity-high/15', border: 'border-severity-high/40', icon: <Bug className="w-3 h-3" /> },
  file: { color: 'text-status-running', bg: 'bg-status-running/15', border: 'border-status-running/40', icon: <FileCode2 className="w-3 h-3" /> },
  function: { color: 'text-accent-green', bg: 'bg-accent-green/10', border: 'border-accent-green/30', icon: <FunctionSquare className="w-3 h-3" /> },
  test: { color: 'text-severity-medium', bg: 'bg-severity-medium/15', border: 'border-severity-medium/40', icon: <FlaskConical className="w-3 h-3" /> },
  commit: { color: 'text-text-secondary', bg: 'bg-bg-elevated', border: 'border-border', icon: <GitCommit className="w-3 h-3" /> },
  pr: { color: 'text-severity-low', bg: 'bg-severity-low/15', border: 'border-severity-low/40', icon: <GitPullRequest className="w-3 h-3" /> },
};

function CustomNode({ data, selected }: NodeProps<NodeData>) {
  const config = nodeTypeConfig[data.type];
  return (
    <div className={cn(
      'rounded-lg border px-3 py-2 min-w-[120px] max-w-[180px] shadow-card transition-all',
      config.bg, config.border,
      selected && 'ring-2 ring-accent-green ring-offset-1 ring-offset-bg-base'
    )}>
      <Handle type="target" position={Position.Top} className="!bg-border !border-border w-2 h-2" />
      <div className={cn('flex items-center gap-1.5 mb-1', config.color)}>
        {config.icon}
        <span className="text-[9px] uppercase font-bold tracking-widest opacity-70">{data.type}</span>
      </div>
      <div className="text-[11px] font-medium text-text-primary leading-tight truncate" title={data.label}>
        {data.label}
      </div>
      {data.meta && (
        <div className="text-[9px] text-text-muted mt-0.5 truncate">{data.meta}</div>
      )}
      <Handle type="source" position={Position.Bottom} className="!bg-border !border-border w-2 h-2" />
    </div>
  );
}

const nodeTypes = { custom: CustomNode };

// ── Demo Graph Data ──────────────────────────────────────────────────────────
const INITIAL_NODES: Node<NodeData>[] = [
  { id: 'bug1', type: 'custom', position: { x: 350, y: 20 }, data: { label: 'PAY-108: Coupon+Discount bug', type: 'bug', meta: 'HIGH severity', severity: 'HIGH' } },
  { id: 'file1', type: 'custom', position: { x: 100, y: 160 }, data: { label: 'shop/pricing.py', type: 'file', meta: '312 lines' } },
  { id: 'file2', type: 'custom', position: { x: 350, y: 160 }, data: { label: 'shop/checkout.py', type: 'file', meta: '228 lines' } },
  { id: 'file3', type: 'custom', position: { x: 600, y: 160 }, data: { label: 'shop/models.py', type: 'file', meta: '456 lines' } },
  { id: 'fn1', type: 'custom', position: { x: 0, y: 300 }, data: { label: 'apply_coupon()', type: 'function', meta: 'pricing.py:42' } },
  { id: 'fn2', type: 'custom', position: { x: 200, y: 300 }, data: { label: 'calculate_total()', type: 'function', meta: 'checkout.py:84' } },
  { id: 'fn3', type: 'custom', position: { x: 400, y: 300 }, data: { label: 'apply_discount()', type: 'function', meta: 'pricing.py:67' } },
  { id: 'fn4', type: 'custom', position: { x: 600, y: 300 }, data: { label: 'Coupon.validate()', type: 'function', meta: 'models.py:188' } },
  { id: 'test1', type: 'custom', position: { x: 50, y: 440 }, data: { label: 'test_coupon_apply', type: 'test', meta: 'FAILED' } },
  { id: 'test2', type: 'custom', position: { x: 250, y: 440 }, data: { label: 'test_checkout_total', type: 'test', meta: 'PASSED' } },
  { id: 'test3', type: 'custom', position: { x: 450, y: 440 }, data: { label: 'test_discount_stack', type: 'test', meta: 'FAILED' } },
  { id: 'commit1', type: 'custom', position: { x: 700, y: 440 }, data: { label: 'a1b2c3d', type: 'commit', meta: 'Fix coupon rate' } },
  { id: 'pr1', type: 'custom', position: { x: 700, y: 580 }, data: { label: 'PR #247', type: 'pr', meta: 'Fix pricing logic' } },
];

const edgeStyle = { stroke: '#1a2a2a', strokeWidth: 1.5 };
const activeEdgeStyle = { stroke: '#00ff8880', strokeWidth: 2 };

const INITIAL_EDGES: Edge[] = [
  { id: 'e-bug1-file1', source: 'bug1', target: 'file1', style: activeEdgeStyle, markerEnd: { type: MarkerType.ArrowClosed, color: '#00ff8880' } },
  { id: 'e-bug1-file2', source: 'bug1', target: 'file2', style: activeEdgeStyle, markerEnd: { type: MarkerType.ArrowClosed, color: '#00ff8880' } },
  { id: 'e-bug1-file3', source: 'bug1', target: 'file3', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-file1-fn1', source: 'file1', target: 'fn1', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-file1-fn3', source: 'file1', target: 'fn3', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-file2-fn2', source: 'file2', target: 'fn2', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-file3-fn4', source: 'file3', target: 'fn4', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-fn1-test1', source: 'fn1', target: 'test1', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-fn2-test2', source: 'fn2', target: 'test2', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-fn3-test3', source: 'fn3', target: 'test3', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-commit1-fn1', source: 'commit1', target: 'fn1', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
  { id: 'e-commit1-pr1', source: 'commit1', target: 'pr1', style: edgeStyle, markerEnd: { type: MarkerType.ArrowClosed } },
];

const NODE_TYPE_LABELS: Record<NodeType, string> = {
  bug: 'Bug Report',
  file: 'Source File',
  function: 'Function',
  test: 'Test Case',
  commit: 'Commit',
  pr: 'Pull Request',
};

function BackendGraphEmbed({ investigationId }: { investigationId: string }) {
  const [available, setAvailable] = useState(false);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('Checking graph availability…');
  const [attempt, setAttempt] = useState(0);
  const url = `${(import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1'}/investigations/${encodeURIComponent(investigationId)}/graphify`;
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 150_000);
    setLoading(true);
    setAvailable(false);
    fetch(url, { signal: controller.signal })
      .then((response) => {
        if (response.ok && response.headers.get('content-type')?.toLowerCase().includes('text/html')) {
          setAvailable(true);
          setMessage('');
        } else {
          setMessage(response.status === 404 ? 'Investigation or graph not found.' : 'Graph unavailable. You can retry.');
        }
      })
      .catch(() => setMessage(controller.signal.aborted ? 'Graph check timed out. You can retry.' : 'Graph unavailable. You can retry.'))
      .finally(() => { clearTimeout(timer); setLoading(false); });
    return () => { clearTimeout(timer); controller.abort(); };
  }, [url, attempt]);
  return <div className="flex h-[calc(100vh-56px)] flex-col bg-bg-base">
    {loading ? <p className="p-6 text-sm text-text-muted">Checking graph availability…</p> : available ?
      <iframe title="Investigation code graph" src={url} sandbox="allow-scripts" className="h-full w-full border-0" /> :
      <div className="m-auto flex flex-col items-center gap-3 p-6 text-center"><p className="text-sm text-text-secondary">{message}</p><button onClick={() => setAttempt((value) => value + 1)} className="rounded border border-border px-3 py-1.5 text-sm text-text-primary">Retry</button></div>}
  </div>;
}

export function CodeGraphPage() {
  const [searchParams] = useSearchParams();
  const investigationId = searchParams.get('investigation_id');
  const [nodes, , onNodesChange] = useNodesState<NodeData>(INITIAL_NODES);
  const [edges, , onEdgesChange] = useEdgesState(INITIAL_EDGES);
  const [selectedNode, setSelectedNode] = useState<Node<NodeData> | null>(null);
  const [search, setSearch] = useState('');
  const rfRef = useRef<ReactFlowInstance<NodeData, unknown> | null>(null);
  const onInit = useCallback((instance: ReactFlowInstance<NodeData, unknown>) => { rfRef.current = instance; }, []);

  if (investigationId) return <BackendGraphEmbed investigationId={investigationId} />;

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node<NodeData>) => {
    setSelectedNode(node);
  }, []);

  const onPaneClick = useCallback(() => {
    setSelectedNode(null);
  }, []);

  const filteredNodeIds = search
    ? new Set(nodes.filter((n) => n.data.label.toLowerCase().includes(search.toLowerCase())).map((n) => n.id))
    : null;
  const matchCount = filteredNodeIds?.size ?? nodes.length;

  return (
    <div className="flex flex-col h-[calc(100vh-56px)]">
      {/* Toolbar */}
      <div className="flex items-center gap-3 px-4 py-2.5 border-b border-border bg-bg-surface shrink-0">
        <div className="flex items-center gap-1.5">
          <span className="text-sm font-semibold text-text-primary">Code Intelligence Graph</span>
          <span className="text-[10px] text-amber-400 bg-amber-950/30 border border-amber-800/40 px-1.5 py-0.5 rounded-full">Demo</span>
        </div>
        <div className="relative ml-2">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-muted" />
          <input
            type="text"
            placeholder="Search nodes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="h-7 w-44 rounded border border-border bg-bg-base pl-8 pr-3 text-xs text-text-secondary placeholder:text-text-muted focus:outline-none focus:border-accent-green/50 transition-colors"
          />
        </div>
        <span className="hidden text-[10px] text-text-muted sm:inline">{matchCount} {search ? 'matches' : 'entities'}</span>
        {/* Legend */}
        <div className="ml-auto flex items-center gap-3 flex-wrap">
          {(Object.entries(NODE_TYPE_LABELS) as [NodeType, string][]).map(([type, label]) => {
            const cfg = nodeTypeConfig[type];
            return (
              <div key={type} className="flex items-center gap-1">
                <span className={cn('w-2 h-2 rounded-sm border', cfg.bg, cfg.border)} />
                <span className="text-[10px] text-text-muted">{label}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Graph + side panel */}
      <div className="flex flex-1 min-h-0">
        <div className="flex-1 min-w-0 relative">
          <div className="absolute bottom-3 left-3 z-10 max-w-sm rounded border border-amber-800/40 bg-bg-surface/95 px-2.5 py-2 text-[10px] leading-relaxed text-amber-200/80 shadow-card">Illustrative sample graph — entities and links are not sourced from your repository or backend.</div>
          {search && matchCount === 0 && <div className="absolute left-1/2 top-5 z-10 -translate-x-1/2 rounded border border-border bg-bg-surface px-3 py-2 text-[11px] text-text-muted">No graph entities match “{search}”.</div>}
          <ReactFlow
            onInit={onInit}
            nodes={filteredNodeIds ? nodes.map((n) => ({ ...n, hidden: !filteredNodeIds.has(n.id) })) : nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onNodeClick={onNodeClick}
            onPaneClick={onPaneClick}
            nodeTypes={nodeTypes}
            fitView
            minZoom={0.3}
            maxZoom={2}
            style={{ background: '#060a0a' }}
          >
            <Background variant={BackgroundVariant.Dots} gap={24} size={1} color="#1a2a2a" />
            <Controls
              style={{ background: '#0a1010', border: '1px solid #1a2a2a' }}
              showFitView
              showZoom
              showInteractive={false}
            />
            <MiniMap
              style={{ background: '#0a1010', border: '1px solid #1a2a2a' }}
              nodeColor={(n) => {
                const t = (n.data as NodeData).type;
                return nodeTypeConfig[t]?.bg ?? '#1a2a2a';
              }}
            />
            <Panel position="top-right">
              <div className="flex flex-col gap-1">
                <button
                  onClick={() => rfRef.current?.zoomIn()}
                  className="p-1.5 rounded border border-border bg-bg-surface text-text-muted hover:text-text-primary transition-colors"
                  title="Zoom in"
                >
                  <ZoomIn className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => rfRef.current?.zoomOut()}
                  className="p-1.5 rounded border border-border bg-bg-surface text-text-muted hover:text-text-primary transition-colors"
                  title="Zoom out"
                >
                  <ZoomOut className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => rfRef.current?.fitView()}
                  className="p-1.5 rounded border border-border bg-bg-surface text-text-muted hover:text-text-primary transition-colors"
                  title="Fit to screen"
                >
                  <Maximize2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </Panel>
          </ReactFlow>
        </div>

        {/* Side panel */}
        {selectedNode && (
          <div className="w-64 border-l border-border bg-bg-surface overflow-y-auto animate-slide-in shrink-0">
            <div className="flex items-center justify-between px-4 py-3 border-b border-border">
              <h3 className="text-xs font-semibold text-text-primary">Node Details</h3>
              <button
                onClick={() => setSelectedNode(null)}
                className="text-text-muted hover:text-text-primary transition-colors"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
            <div className="p-4 space-y-3">
              {(() => {
                const cfg = nodeTypeConfig[selectedNode.data.type];
                return (
                  <>
                    <div className={cn('flex items-center gap-2 px-2 py-1.5 rounded border', cfg.bg, cfg.border, cfg.color)}>
                      {cfg.icon}
                      <span className="text-[10px] font-bold uppercase tracking-wider">
                        {NODE_TYPE_LABELS[selectedNode.data.type]}
                      </span>
                    </div>
                    <div>
                      <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">Name</div>
                      <p className="text-sm font-medium text-text-primary">{selectedNode.data.label}</p>
                    </div>
                    {selectedNode.data.meta && (
                      <div>
                        <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">Details</div>
                        <p className="text-xs text-text-secondary">{selectedNode.data.meta}</p>
                      </div>
                    )}
                    <div>
                      <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">Node ID</div>
                      <p className="text-[10px] font-mono text-text-muted">{selectedNode.id}</p>
                    </div>
                    <div className="flex items-start gap-1.5 rounded bg-bg-card border border-border p-2 text-[10px] text-text-muted">
                      <Info className="w-3 h-3 mt-0.5 shrink-0" />
                      This graph visualizes relationships between code entities and bug reports for the demo investigation.
                    </div>
                  </>
                );
              })()}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

