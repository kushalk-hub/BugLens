import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, FileCode2, GitBranch, Info, Loader2, Network, RefreshCw, Search } from 'lucide-react';
import { getGraphifyMeta, getGraphifyUrl, getRecentInvestigations, getReport, probeGraphify, type RecentInvestigation } from '@/services/investigations';
import { getImpact } from '@/services/verification';
import type { ReportResponse } from '@/types';
import type { ImpactAnalysisResponse } from '@/services/verification';
type GraphifyMeta = { status?: string; reason?: string; graphify_url?: string; nodes?: number; relationships?: number; generated_at?: string; schema_version?: string | null; };
import { useAuth } from '@/contexts/AuthContext';

export function CodeGraphPage() {
  const { activeProject } = useAuth();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingArtifact, setLoadingArtifact] = useState(false);
  const [error, setError] = useState('');
  const [meta, setMeta] = useState<GraphifyMeta | null>(null);
  const [report, setReport] = useState<ReportResponse | null>(null);
  const [impact, setImpact] = useState<ImpactAnalysisResponse | null>(null);
  const [artifactOk, setArtifactOk] = useState<boolean | null>(null);

  useEffect(() => {
    if (!activeProject) return;
    setLoading(true);
    getRecentInvestigations(activeProject.id)
      .then((list) => {
        setItems(list);
        if (list.length && !selectedId) setSelectedId(list[0].id);
      })
      .catch((e: any) => setError(e?.message || 'Failed to load investigations'))
      .finally(() => setLoading(false));
  }, [activeProject?.id]);

  const filtered = useMemo(() => items.filter(i => i.title.toLowerCase().includes(search.toLowerCase()) || i.id.includes(search)), [items, search]);
  const selected = items.find(i => i.id === selectedId);

  const load = async (id: string) => {
    if (!id) return;
    setLoadingArtifact(true); setError(''); setArtifactOk(null);
    try {
      const [m, r] = await Promise.all([getGraphifyMeta(id) as Promise<any>, getReport(id)]);
      setMeta(m); setReport(r);
      try { setImpact(await getImpact(id)); } catch { setImpact(null); }
      if (m.status === 'READY' && m.graphify_url) {
        const res = await probeGraphify(getGraphifyUrl(id), 30000).catch(() => null);
        setArtifactOk(res ? res.ok : false);
      } else {
        setArtifactOk(false);
      }
    } catch (e: any) {
      setError(e?.message || 'Failed to load code intelligence artifacts');
      setMeta(null); setReport(null); setImpact(null);
    } finally { setLoadingArtifact(false); }
  };

  useEffect(() => { if (selectedId) void load(selectedId); }, [selectedId]);

  const locations = report?.code_locations || [];
  const files = Array.from(new Set(locations.map(l => l.file_path).filter(Boolean)));

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-5 animate-fade-in">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-xl font-bold text-text-primary flex items-center gap-2"><Network className="w-5 h-5 text-accent-green" />Code Intelligence</h1>
          <p className="text-xs text-text-muted mt-0.5">Real investigation artifacts: graphify visualization, localized code locations, and impact analysis. No demo graph data.</p>
        </div>
        <button onClick={() => selectedId && load(selectedId)} className="flex items-center gap-2 text-xs px-3 py-2 rounded border border-border text-text-secondary hover:text-text-primary"><RefreshCw className={`w-3.5 h-3.5 ${loadingArtifact?'animate-spin':''}`} />Refresh</button>
      </div>

      {error && <div className="rounded border border-red-900/40 bg-red-950/20 px-3 py-2 text-xs text-red-300 flex items-center gap-2"><AlertCircle className="w-4 h-4" />{error}</div>}

      <div className="grid grid-cols-1 xl:grid-cols-[320px_minmax(0,1fr)] gap-4">
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-3">
          <div className="text-sm font-semibold text-text-primary">Investigation</div>
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-muted" />
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search investigations" className="w-full h-9 rounded border border-border bg-bg-base pl-8 pr-3 text-xs text-text-secondary" />
          </div>
          <div className="max-h-[420px] overflow-auto space-y-1">
            {loading ? <div className="text-xs text-text-muted">Loading...</div> : filtered.map(item => (
              <button key={item.id} onClick={() => setSelectedId(item.id)} className={`w-full text-left rounded border px-3 py-2 ${selectedId===item.id?'border-accent-green/40 bg-accent-green/5':'border-border bg-bg-elevated hover:bg-bg-hover'}`}>
                <div className="text-xs text-text-primary truncate">{item.title}</div>
                <div className="text-[10px] text-text-muted font-mono mt-1">{item.id.slice(0,8)} • {item.status}</div>
              </button>
            ))}
            {!loading && !filtered.length && <div className="text-xs text-text-muted">No investigations found for this project.</div>}
          </div>
        </div>

        <div className="space-y-4 min-w-0">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Stat label="Graph status" value={meta?.status || '—'} />
            <Stat label="Nodes" value={meta?.nodes ?? '—'} />
            <Stat label="Relationships" value={meta?.relationships ?? '—'} />
            <Stat label="Localized files" value={files.length} />
          </div>

          <div className="rounded-lg border border-border bg-bg-card p-4">
            <div className="flex items-center justify-between gap-3 flex-wrap mb-3">
              <div>
                <div className="text-sm font-semibold text-text-primary">Graph artifact</div>
                <div className="text-[11px] text-text-muted">{meta?.reason || (selected ? `Investigation ${selected.id.slice(0,8)}` : 'Select an investigation')}</div>
              </div>
              {selected && <Link to={`/investigations/${selected.id}`} className="text-xs text-accent-green hover:underline">Open investigation</Link>}
            </div>
            {loadingArtifact && <div className="text-xs text-text-muted flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin"/>Loading artifact...</div>}
            {!loadingArtifact && meta?.status === 'READY' && (
              <div className="space-y-2">
                {artifactOk === false && <div className="text-[11px] text-amber-300">Graphify artifact endpoint did not respond successfully. You can still open the investigation report.</div>}
                <iframe title="Code graph artifact" src={getGraphifyUrl(selectedId)} className="w-full h-[520px] rounded border border-border bg-white" />
              </div>
            )}
            {!loadingArtifact && meta && meta.status !== 'READY' && (
              <div className="rounded border border-border bg-bg-elevated p-4 text-xs text-text-muted">
                <div className="flex items-start gap-2"><Info className="w-4 h-4 mt-0.5 text-text-secondary" /><div>
                  <div className="text-text-primary font-medium">Graph artifact unavailable</div>
                  <div className="mt-1">{meta.reason || 'No graph artifact was generated for this investigation.'}</div>
                  <div className="mt-2">This page only shows real backend-generated artifacts. Run an investigation with repository/code analysis available to generate graph data.</div>
                </div></div>
              </div>
            )}
            {!loadingArtifact && !meta && !loading && <div className="text-xs text-text-muted">Select an investigation to load real code intelligence artifacts.</div>}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-sm font-semibold text-text-primary mb-3 flex items-center gap-2"><FileCode2 className="w-4 h-4 text-accent-green"/>Localized code locations</div>
              <div className="space-y-2 max-h-[320px] overflow-auto">
                {locations.map((loc, i) => (
                  <div key={i} className="rounded border border-border bg-bg-elevated p-2">
                    <div className="text-xs text-text-primary font-mono break-all">{loc.file_path}{loc.start_line ? `:${loc.start_line}` : ''}{loc.end_line && loc.end_line !== loc.start_line ? `-${loc.end_line}` : ''}</div>
                    <div className="text-[10px] text-text-muted mt-1">{[(loc as any).symbol_name, (loc as any).reason, (loc as any).match_reason].filter(Boolean).join(' • ') || 'Localized by investigation'}</div>
                  </div>
                ))}
                {!locations.length && <div className="text-xs text-text-muted">No code locations were produced for this investigation.</div>}
              </div>
            </div>

            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="text-sm font-semibold text-text-primary mb-3 flex items-center gap-2"><GitBranch className="w-4 h-4 text-accent-green"/>Impact analysis</div>
              {impact ? (
                <div className="space-y-3 text-xs">
                  <div className="text-text-muted">Status: <span className="text-text-primary">{impact.status}</span> • Changed files: {impact.changed_files.length}</div>
                  <div>
                    <div className="text-[10px] text-text-muted mb-1">Candidate changed files</div>
                    <div className="space-y-1 max-h-[120px] overflow-auto">{impact.changed_files.map((f,i)=><div key={i} className="font-mono text-[11px] text-text-secondary break-all">{f}</div>)}{!impact.changed_files.length && <div className="text-text-muted">None</div>}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-text-muted mb-1">Impacted tests</div>
                    <div className="space-y-1 max-h-[120px] overflow-auto">{impact.impacted_tests.map((t,i)=><div key={i} className="font-mono text-[11px] text-text-secondary break-all">{t}</div>)}{!impact.impacted_tests.length && <div className="text-text-muted">No impacted tests identified.</div>}</div>
                  </div>
                  {impact.reasons?.length > 0 && <div className="text-[11px] text-text-muted">{impact.reasons.join(' ')}</div>}
                </div>
              ) : (
                <div className="text-xs text-text-muted">Impact analysis unavailable for this investigation (may require repository mapping or analysis artifacts).</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-lg border border-border bg-bg-card p-3">
      <div className="text-[10px] uppercase tracking-wide text-text-muted">{label}</div>
      <div className="mt-1 text-lg font-semibold text-text-primary">{String(value ?? '—')}</div>
    </div>
  );
}

