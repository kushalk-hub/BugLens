import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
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
import { useAuth } from '@/contexts/AuthContext';

function message(error: unknown): string {
  return error instanceof ApiError ? error.message : error instanceof Error ? error.message : String(error);
}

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

  useEffect(() => {
    let active = true;
    setLoadingList(true);
    getRecentInvestigations(activeProject?.id)
      .then((list) => {
        if (!active) return;
        setItems(list);
        if (list[0]) setSelectedId(list[0].id);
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
  }, [selectedId]);

  const locations = report?.code_locations ?? [];
  const direct = impact?.direct ?? [];
  const transitive = impact?.transitive ?? [];

  return (
    <div className="mx-auto max-w-7xl space-y-5 p-5 md:p-7">
      <div className="flex flex-wrap items-end justify-between gap-3 border-b-2 border-black pb-4">
        <div>
          <div className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#0055ff]">Evidence &amp; Code</div>
          <h1 className="mt-1 font-headline text-2xl font-bold text-black">Code Dependency Graph</h1>
          <p className="mt-1 text-xs text-[#555]">
            Indexed Graphify relationships, localized code, and dependency impact. Only observed edges are shown.
          </p>
        </div>
        {meta?.available && (
          <a
            href={getGraphifyUrl(selectedId)}
            target="_blank"
            rel="noopener noreferrer"
            className="border-2 border-black bg-[#ffcc00] px-3.5 py-2 font-headline text-xs font-bold text-black shadow-brutal transition-all hover:translate-x-[1px] hover:translate-y-[1px] hover:shadow-brutal-sm"
          >
            Open graph artifact ↗
          </a>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3 border-2 border-black bg-white p-3 shadow-brutal-sm">
        <label htmlFor="graph-investigation" className="font-headline text-xs font-bold uppercase">Investigation</label>
        <select
          id="graph-investigation"
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          disabled={loadingList || items.length === 0}
          className="min-w-[280px] flex-1 border-2 border-black bg-[#f5f0e8] px-3 py-1.5 font-body text-xs text-black focus:outline-none"
        >
          <option value="">{loadingList ? 'Loading…' : items.length ? 'Select investigation' : 'No investigations available'}</option>
          {items.map((item) => (
            <option key={item.id} value={item.id}>{item.title} ({item.id.slice(0, 8)})</option>
          ))}
        </select>
        {loading && <span className="font-mono text-xs font-bold text-[#0055ff]">LOADING…</span>}
      </div>

      {error && (
        <div className="border-2 border-[#b3261e] bg-[#fdeceb] px-3 py-2 text-xs font-medium text-[#8c1d18]">{error}</div>
      )}

      {!selectedId && !loadingList && (
        <div className="border-2 border-black bg-white p-8 text-center shadow-brutal-sm">
          <div className="font-headline text-sm font-bold">No investigation selected</div>
          <p className="mt-1 text-xs text-[#555]">Submit a bug first to generate indexed code relationships.</p>
          <Link to="/submit" className="mt-4 inline-block border-2 border-black bg-[#ffcc00] px-4 py-2 font-headline text-xs font-bold shadow-brutal">Submit a bug</Link>
        </div>
      )}

      {selectedId && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <Stat label="Files" value={meta ? meta.files : '—'} />
            <Stat label="Symbols" value={meta ? meta.symbols : '—'} />
            <Stat label="Edges" value={meta ? meta.edges : '—'} />
            <Stat label="Direct impact" value={impact ? direct.length : '—'} />
            <Stat label="Transitive impact" value={impact ? transitive.length : '—'} />
          </div>

          {meta && !meta.available && (
            <div className="border-2 border-[#a36b00] bg-[#fff4d6] px-3 py-2 text-xs text-[#7a5000]">
              Graph artifact unavailable: {meta.origin}. This page shows only data returned by the backend; no relationships are invented.
            </div>
          )}

          {impact && (
            <div className="border-2 border-black bg-white p-4 shadow-brutal-sm">
              <div className="font-headline text-sm font-bold">Impact provenance</div>
              <div className="mt-2 grid gap-2 font-mono text-[11px] text-[#4a4a4a] sm:grid-cols-2">
                <div>REPO: <span className="font-bold text-black">{impact.repo}</span></div>
                <div>GRAPH VERSION: <span className="font-bold text-black">{impact.graph_version || '—'}</span></div>
              </div>
              {impact.disclaimer && (
                <div className="mt-3 border-l-4 border-[#ffcc00] bg-[#f5f0e8] px-3 py-2 text-xs text-[#4a4a4a]">
                  {impact.disclaimer}
                </div>
              )}
            </div>
          )}

          {graphData ? (
            <section className="border-2 border-black bg-white p-4 shadow-brutal-sm">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b-2 border-black pb-2">
                <h2 className="font-headline text-sm font-bold">Interactive dependency graph</h2>
                <span className="font-mono text-[10px] text-[#555]">
                  schema={graphData.schema || 'unknown'}
                  {graphData.truncated ? ' · truncated' : ''}
                </span>
              </div>
              <InteractiveCodeGraph
                data={graphData}
                impactEdges={[...direct, ...transitive]}
                affectedTests={impact?.affected_tests ?? []}
                locations={locations}
              />
            </section>
          ) : (
            <div className="border-2 border-[#a36b00] bg-[#fff4d6] px-3 py-2 text-xs text-[#7a5000]">
              Interactive graph data is not available yet; use “Open graph artifact ↗” for the rendered HTML or wait for artifact generation.
            </div>
          )}

          <div className="grid gap-4 lg:grid-cols-2">
            <Panel title="Localized code locations" count={locations.length}>
              <div className="max-h-[380px] space-y-2 overflow-auto">
                {locations.map((loc, i) => (
                  <div key={i} className="border-2 border-black bg-[#f5f0e8] p-2.5">
                    <div className="break-all font-mono text-xs font-bold text-black">
                      {loc.file_path}{loc.start_line ? `:${loc.start_line}` : ''}
                      {loc.end_line && loc.end_line !== loc.start_line ? `-${loc.end_line}` : ''}
                    </div>
                    <div className="mt-1 text-[11px] text-[#555]">
                      {[loc.symbol, loc.reason].filter(Boolean).join(' · ') || 'Localized by investigation'}
                    </div>
                  </div>
                ))}
                {!locations.length && <p className="text-xs text-[#555]">No code locations were produced for this investigation.</p>}
              </div>
            </Panel>

            <Panel title="Direct dependency edges" count={direct.length}>
              <div className="max-h-[380px] space-y-2 overflow-auto">
                {direct.map((edge, i) => (
                  <EdgeRow key={i} edge={edge} />
                ))}
                {!direct.length && <p className="text-xs text-[#555]">No direct dependency edges observed.</p>}
              </div>
            </Panel>

            <Panel title="Transitive dependency edges" count={transitive.length}>
              <div className="max-h-[380px] space-y-2 overflow-auto">
                {transitive.map((edge, i) => (
                  <EdgeRow key={i} edge={edge} />
                ))}
                {!transitive.length && <p className="text-xs text-[#555]">No transitive dependency edges observed.</p>}
              </div>
            </Panel>

            <Panel title="Affected tests" count={impact?.affected_tests.length ?? 0}>
              <div className="max-h-[380px] space-y-2 overflow-auto">
                {(impact?.affected_tests ?? []).map((test, i) => (
                  <div key={i} className="border border-black bg-[#f5f0e8] px-2.5 py-1.5 font-mono text-[11px] break-all">{test}</div>
                ))}
                {!impact?.affected_tests.length && (
                  <p className="text-xs text-[#555]">No affected tests identified by the indexed graph.</p>
                )}
              </div>
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="border-2 border-black bg-white p-3 shadow-brutal-sm">
      <div className="font-mono text-[10px] font-bold uppercase text-[#666]">{label}</div>
      <div className="mt-1 font-headline text-xl font-bold text-black">{value}</div>
    </div>
  );
}

function Panel({ title, count, children }: { title: string; count: number; children: React.ReactNode }) {
  return (
    <section className="border-2 border-black bg-white p-4 shadow-brutal-sm">
      <div className="mb-3 flex items-center justify-between border-b-2 border-black pb-2">
        <h2 className="font-headline text-sm font-bold">{title}</h2>
        <span className="border-2 border-black bg-[#ffcc00] px-2 py-0.5 font-mono text-[11px] font-bold">{count}</span>
      </div>
      {children}
    </section>
  );
}

function EdgeRow({ edge }: { edge: { src: string; dst: string; edge_type: string; depth: number; source: string } }) {
  return (
    <div className="border border-black bg-[#f5f0e8] p-2.5">
      <div className="break-all font-mono text-[11px] text-black">{edge.src} → {edge.dst}</div>
      <div className="mt-1 flex flex-wrap gap-2 font-mono text-[10px] text-[#555]">
        <span className="border border-black bg-white px-1.5">{edge.edge_type}</span>
        <span>depth={edge.depth}</span>
        <span>source={edge.source}</span>
      </div>
    </div>
  );
}
