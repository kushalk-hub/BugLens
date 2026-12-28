import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, Network, RefreshCw } from 'lucide-react';
import { ApiError } from '@/services/apiClient';
import {
  getGraphifyGraph,
  getGraphifyMeta,
  getGraphifyUrl,
  getRecentInvestigations,
  getReport,
  type RecentInvestigation,
} from '@/services/investigations';
import { getImpact, type ImpactAnalysisResponse } from '@/services/verification';
import type { GraphifyMetaResponse, InteractiveGraphData, ReportResponse } from '@/types';
import { InteractiveCodeGraph } from '@/components/InteractiveCodeGraph';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  Field,
  MetricCard,
  Select,
} from '@/components/ui';
import { useAuth } from '@/contexts/AuthContext';
import { cn } from '@/lib/utils';

function message(error: unknown): string {
  return error instanceof ApiError ? error.message : error instanceof Error ? error.message : String(error);
}

type ImpactEdge = ImpactAnalysisResponse['direct'][number];

export function CodeGraphPage() {
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [loadingList, setLoadingList] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [meta, setMeta] = useState<GraphifyMetaResponse | null>(null);
  const [graphData, setGraphData] = useState<InteractiveGraphData | null>(null);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [impact, setImpact] = useState<ImpactAnalysisResponse | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let active = true;
    setLoadingList(true);
    getRecentInvestigations(activeProject?.id)
      .then((list) => {
        if (!active) return;
        setItems(list);
        setSelectedId((current) => (list.some((i) => i.id === current) ? current : list[0]?.id ?? ''));
      })
      .catch((e: unknown) => { if (active) setError(message(e)); })
      .finally(() => { if (active) setLoadingList(false); });
    return () => { active = false; };
  }, [activeProject?.id]);

  useEffect(() => {
    if (!selectedId) { setMeta(null); setGraphData(null); setReport(null); setImpact(null); return; }
    let active = true;
    setLoading(true);
    setError('');
    Promise.allSettled([
      getGraphifyMeta(selectedId),
      getGraphifyGraph(selectedId),
      getReport(selectedId),
      getImpact(selectedId),
    ]).then(([metaRes, graphRes, reportRes, impactRes]) => {
      if (!active) return;
      setMeta(metaRes.status === 'fulfilled' ? metaRes.value : null);
      setGraphData(graphRes.status === 'fulfilled' ? graphRes.value : null);
      setReport(reportRes.status === 'fulfilled' ? reportRes.value : null);
      setImpact(impactRes.status === 'fulfilled' ? impactRes.value : null);
      const failures = [metaRes, reportRes, impactRes].filter((r) => r.status === 'rejected');
      if (failures.length === 3) {
        setError((failures[0] as PromiseRejectedResult).reason instanceof Error
          ? message((failures[0] as PromiseRejectedResult).reason)
          : 'Graph artifacts unavailable for this investigation.');
      }
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [selectedId, tick]);

  const locations = report?.code_locations ?? [];
  const direct = impact?.direct ?? [];
  const transitive = impact?.transitive ?? [];
  const affectedTests = impact?.affected_tests ?? [];

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <PageHeader
        eyebrow="Evidence & Code"
        title="Code Dependency Graph"
        actions={
          <>
            {meta?.available && (
              <Button variant="primary" size="sm" asChild>
                <a href={getGraphifyUrl(selectedId)} target="_blank" rel="noopener noreferrer">
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden /> Open graph artifact
                </a>
              </Button>
            )}
            <Button variant="secondary" size="sm" onClick={() => setTick((t) => t + 1)} disabled={loading || !selectedId}>
              <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} aria-hidden /> Refresh
            </Button>
          </>
        }
      />
      <p className="mt-2 max-w-3xl text-xs text-ink-muted">
        Indexed Graphify relationships, localized code, and dependency impact. Only observed edges are shown.
      </p>

      <Card className="mt-5">
        <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Field label="Investigation" htmlFor="graph-investigation" className="flex-1">
            <Select
              id="graph-investigation"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              disabled={loadingList || items.length === 0}
            >
              <option value="">{loadingList ? 'Loading…' : items.length ? 'Select investigation' : 'No investigations available'}</option>
              {items.map((item) => (
                <option key={item.id} value={item.id}>{item.title} ({item.id.slice(0, 8)})</option>
              ))}
            </Select>
          </Field>
          {loading && <Badge tone="running">Loading graph data…</Badge>}
        </CardContent>
      </Card>

      {error && <div className="mt-4"><ErrorState code="GRAPH_UNAVAILABLE" message={error} onRetry={() => setTick((t) => t + 1)} /></div>}

      {!selectedId && !loadingList && (
        <div className="mt-5">
          <EmptyState
            icon="account_tree"
            title="No investigation selected"
            body="Submit a bug first to generate indexed code relationships."
            action={
              <Button variant="primary" size="sm" asChild>
                <Link to="/submit">Submit a bug</Link>
              </Button>
            }
          />
        </div>
      )}

      {selectedId && (
        <>
          <div className="mt-5 grid grid-cols-2 gap-4 lg:grid-cols-5">
            <MetricCard label="Files" value={loading ? '…' : meta ? meta.files : '—'} hint="Graphify metadata" />
            <MetricCard label="Symbols" value={loading ? '…' : meta ? meta.symbols : '—'} hint="Graphify metadata" />
            <MetricCard label="Edges" value={loading ? '…' : meta ? meta.edges : '—'} hint="Graphify metadata" />
            <MetricCard label="Direct impact" value={loading ? '…' : impact ? direct.length : '—'} hint="Depth 1" tone="accent" />
            <MetricCard label="Transitive impact" value={loading ? '…' : impact ? transitive.length : '—'} hint="Depth 2+" tone="warning" />
          </div>

          {meta && !meta.available && (
            <div className="mt-4 flex items-start gap-2.5 border-l-4 border-l-[#a36b00] bg-accent-yellow-soft px-3.5 py-3 text-xs text-[#7a5000]">
              <Badge tone="warning">Unavailable</Badge>
              <span>Graph artifact unavailable: {meta.origin}. This page shows only data returned by the backend; no relationships are invented.</span>
            </div>
          )}

          {impact && (
            <Card className="mt-4">
              <CardContent className="py-3.5">
                <p className="bl-label mb-1.5 flex items-center gap-1.5"><Network className="h-3.5 w-3.5 text-accent-green" aria-hidden /> Impact provenance</p>
                <div className="grid gap-2 font-mono text-[11px] text-ink-secondary sm:grid-cols-2">
                  <div>REPO: <strong className="text-ink">{impact.repo}</strong></div>
                  <div>GRAPH VERSION: <strong className="text-ink">{impact.graph_version || '—'}</strong></div>
                </div>
                {impact.disclaimer && (
                  <p className="mt-2.5 border-l-4 border-l-accent-yellow bg-bg-elevated/40 px-3 py-2 text-xs text-ink-secondary">
                    {impact.disclaimer}
                  </p>
                )}
              </CardContent>
            </Card>
          )}

          <section className="mt-5" aria-label="Interactive dependency graph">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-headline text-sm font-bold text-ink">Interactive dependency graph</h2>
              {graphData && (
                <span className="font-mono text-[10px] text-ink-muted">
                  schema={graphData.schema || 'unknown'}{graphData.truncated ? ' · truncated' : ''}
                </span>
              )}
            </div>
            {graphData ? (
              <Card>
                <CardContent>
                  <InteractiveCodeGraph
                    data={graphData}
                    impactEdges={[...direct, ...transitive]}
                    affectedTests={affectedTests}
                    locations={locations}
                    loading={loading}
                  />
                </CardContent>
              </Card>
            ) : loading ? (
              <Card><CardContent><InteractiveCodeGraph data={{ nodes: [], edges: [] }} impactEdges={[]} affectedTests={[]} locations={[]} loading /></CardContent></Card>
            ) : (
              <div className="border-l-4 border-l-[#a36b00] bg-accent-yellow-soft px-3.5 py-3 text-xs text-[#7a5000]">
                Interactive graph data is not available yet; use “Open graph artifact” for the rendered HTML or wait for artifact generation.
              </div>
            )}
          </section>

          <div className="mt-5 grid gap-4 lg:grid-cols-2">
            <Panel title="Localized code locations" count={locations.length}>
              <div role="region" aria-label="Localized code locations list" tabIndex={0} className="max-h-[380px] space-y-2 overflow-auto bl-scroll">
                {locations.map((loc, i) => (
                  <div key={i} className="border border-border-subtle bg-bg-elevated/40 p-2.5">
                    <div className="break-all font-mono text-xs font-bold text-ink">
                      {loc.file_path}{loc.start_line ? `:${loc.start_line}` : ''}
                      {loc.end_line && loc.end_line !== loc.start_line ? `-${loc.end_line}` : ''}
                    </div>
                    <div className="mt-1 text-[11px] text-ink-secondary">
                      {[loc.symbol, loc.reason].filter(Boolean).join(' · ') || 'Localized by investigation'}
                    </div>
                  </div>
                ))}
                {!locations.length && <p className="text-xs text-ink-muted">No code locations were produced for this investigation.</p>}
              </div>
            </Panel>

            <Panel title="Direct dependency edges" count={direct.length}>
              <div role="region" aria-label="Direct dependency edges list" tabIndex={0} className="max-h-[380px] space-y-2 overflow-auto bl-scroll">
                {direct.map((edge, i) => <EdgeRow key={i} edge={edge} />)}
                {!direct.length && <p className="text-xs text-ink-muted">No direct dependency edges observed.</p>}
              </div>
            </Panel>

            <Panel title="Transitive dependency edges" count={transitive.length}>
              <div role="region" aria-label="Transitive dependency edges list" tabIndex={0} className="max-h-[380px] space-y-2 overflow-auto bl-scroll">
                {transitive.map((edge, i) => <EdgeRow key={i} edge={edge} />)}
                {!transitive.length && <p className="text-xs text-ink-muted">No transitive dependency edges observed.</p>}
              </div>
            </Panel>

            <Panel title="Affected tests" count={affectedTests.length}>
              <div role="region" aria-label="Affected tests list" tabIndex={0} className="max-h-[380px] space-y-2 overflow-auto bl-scroll">
                {affectedTests.map((test, i) => (
                  <div key={i} className="break-all border border-border-subtle bg-bg-elevated/40 px-2.5 py-1.5 font-mono text-[11px] text-ink">{test}</div>
                ))}
                {!affectedTests.length && (
                  <p className="text-xs text-ink-muted">No affected tests identified by the indexed graph.</p>
                )}
              </div>
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}

function Panel({ title, count, children }: { title: string; count: number; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader className="bg-bg-elevated/40">
        <div className="flex items-center justify-between gap-3">
          <CardTitle title={title} />
          <Badge tone="info">{count}</Badge>
        </div>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function EdgeRow({ edge }: { edge: ImpactEdge }) {
  return (
    <div className="border border-border-subtle bg-bg-elevated/40 p-2.5">
      <div className="break-all font-mono text-[11px] text-ink">{edge.src} → {edge.dst}</div>
      <div className="mt-1 flex flex-wrap gap-2 font-mono text-[10px] text-ink-muted">
        <Badge tone="neutral">{edge.edge_type}</Badge>
        <span>depth={edge.depth}</span>
        <span>source={edge.source}</span>
      </div>
    </div>
  );
}
