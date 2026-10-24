import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, Gauge, RefreshCw, ShieldAlert, TrendingUp } from 'lucide-react';
import { EmptyState, ErrorPanel, LoadingPanel, PageHeader } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { useAuth } from '@/contexts/AuthContext';
import { ApiError } from '@/services/apiClient';
import { analyzeRisk, listRepositories, listRiskAnalyses } from '@/services/platform';
import { cn } from '@/lib/utils';
import type { Repository, RiskAnalysis } from '@/types';

function errorText(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return err instanceof Error ? err.message : fallback;
}

const LEVEL_STYLE: Record<RiskAnalysis['level'], string> = {
  LOW: 'bg-[#d1fae5] text-black',
  MEDIUM: 'bg-[#ffcc00] text-black',
  HIGH: 'bg-[#ff8a00] text-black',
  CRITICAL: 'bg-[#e63b2e] text-white',
};

export function RiskAnalysisPage() {
  const { activeProject } = useAuth();
  const [analyses, setAnalyses] = useState<RiskAnalysis[]>([]);
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [repositoryId, setRepositoryId] = useState('');
  const [selectedId, setSelectedId] = useState('');
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');

  const selected = analyses.find((item) => item.id === selectedId) ?? analyses[0] ?? null;

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [history, repos] = await Promise.all([
        listRiskAnalyses(activeProject?.id),
        listRepositories(activeProject?.id),
      ]);
      setAnalyses(history);
      setRepositories(repos);
      if (!selectedId && history[0]) setSelectedId(history[0].id);
    } catch (err) {
      setError(errorText(err, 'Risk analyses could not be loaded.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeProject) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeProject?.id]);

  const run = async () => {
    setRunning(true);
    setError('');
    try {
      const analysis = await analyzeRisk({
        project_id: activeProject?.id,
        repository_id: repositoryId || null,
      });
      const history = await listRiskAnalyses(activeProject?.id);
      setAnalyses(history.length ? history : [analysis]);
      setSelectedId(analysis.id);
    } catch (err) {
      setError(errorText(err, 'Risk analysis failed.'));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-6 md:p-8">
      <PageHeader
        title="Proactive Risk Analysis"
        eyebrow="BugLens / Release Intelligence"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <LButton variant="white" onClick={() => void load()} disabled={loading || running}>
              <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} /> Refresh
            </LButton>
            <LButton variant="yellow" onClick={() => void run()} disabled={running}>
              <Gauge className="h-3.5 w-3.5" /> {running ? 'Analyzing…' : 'Run analysis'}
            </LButton>
          </div>
        }
      />

      <p className="mt-3 font-body text-sm text-[#4a4a4a]">
        Deterministic release risk from the indexed defect corpus, recorded test outcomes and the
        code graph. Every driver and its weight is shown; missing data is reported, not guessed.
      </p>

      {error && (
        <div className="mt-4">
          <ErrorPanel code="RISK_ERROR" message={error} onRetry={() => void load()} />
        </div>
      )}

      <section className="mt-5 flex flex-col gap-3 border-2 border-black bg-white p-4 shadow-brutal sm:flex-row sm:items-end">
        <label className="flex flex-1 flex-col gap-1">
          <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-black">
            Code graph scope (optional)
          </span>
          <select
            value={repositoryId}
            onChange={(event) => setRepositoryId(event.target.value)}
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          >
            <option value="">Project-wide (all indexed graphs)</option>
            {repositories.map((repo) => (
              <option key={repo.id} value={repo.id}>
                {repo.name} · {repo.status}
              </option>
            ))}
          </select>
        </label>
        <p className="font-mono text-[10px] text-[#555] sm:max-w-xs">
          The score formula is volume (35) + unresolved (25) + test failures (20) + graph surface
          (10), capped at 100.
        </p>
      </section>

      {loading ? (
        <div className="mt-6">
          <LoadingPanel message="Loading risk analyses…" />
        </div>
      ) : !selected ? (
        <div className="mt-6">
          <EmptyState
            icon="shield"
            title="No risk analysis yet"
            body="Run the deterministic analysis over the indexed corpus, test outcomes and code graph."
            action={
              <LButton variant="yellow" onClick={() => void run()} disabled={running}>
                Run analysis
              </LButton>
            }
          />
        </div>
      ) : (
        <div className="mt-6 flex flex-col gap-4">
          <section className="grid gap-4 lg:grid-cols-[280px_1fr]">
            <div className="border-2 border-black bg-white p-5 shadow-brutal">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4" />
                <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#555]">
                  Release risk
                </span>
              </div>
              <p className="mt-2 font-headline text-6xl font-bold text-black">{selected.score}</p>
              <span
                className={cn(
                  'mt-2 inline-block border-2 border-black px-2 py-0.5 font-mono text-xs font-bold uppercase',
                  LEVEL_STYLE[selected.level]
                )}
              >
                {selected.level}
              </span>
              <p className="mt-3 font-mono text-[10px] text-[#555]">
                {selected.scope} scope · {new Date(selected.created_at).toLocaleString()}
              </p>
              <p className="mt-1 font-mono text-[10px] text-[#555]">
                {selected.repository_id ? `repo ${selected.repository_id.slice(0, 8)}` : 'all indexed graphs'}
              </p>
            </div>

            <div className="border-2 border-black bg-white p-5 shadow-brutal">
              <div className="flex items-center gap-2 border-b-2 border-black pb-2">
                <TrendingUp className="h-4 w-4" />
                <h2 className="font-headline text-sm font-bold text-black">Score drivers</h2>
              </div>
              <div className="mt-3 flex flex-col gap-2">
                {selected.evidence.map((item) => (
                  <div key={item.signal} className="border border-black bg-[#faf7f2] p-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-[11px] font-bold text-black">{item.signal}</span>
                      <span className="font-mono text-[11px] font-bold text-[#0055ff]">
                        +{item.weight}
                      </span>
                    </div>
                    <p className="mt-0.5 font-mono text-[10px] text-[#333]">{item.value}</p>
                    <p className="mt-0.5 font-body text-[11px] text-[#555]">{item.detail}</p>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="grid gap-4 lg:grid-cols-2">
            <div className="border-2 border-black bg-white p-5 shadow-brutal">
              <div className="flex items-center gap-2 border-b-2 border-black pb-2">
                <Activity className="h-4 w-4" />
                <h2 className="font-headline text-sm font-bold text-black">Module risk ranking</h2>
              </div>
              {selected.modules.length === 0 ? (
                <p className="mt-3 font-body text-xs text-[#555]">No component data in the corpus.</p>
              ) : (
                <table className="mt-3 w-full border-collapse font-mono text-[11px]">
                  <thead>
                    <tr className="border-b border-black text-left">
                      <th className="py-1">Module</th>
                      <th className="py-1 text-right">Defects</th>
                      <th className="py-1 text-right">Unresolved</th>
                      <th className="py-1 text-right">Risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selected.modules.map((module) => (
                      <tr key={module.name} className="border-b border-black/10">
                        <td className="max-w-[220px] truncate py-1 font-bold text-black">{module.name}</td>
                        <td className="py-1 text-right">{module.defect_count}</td>
                        <td className="py-1 text-right">{module.unresolved}</td>
                        <td className="py-1 text-right font-bold text-[#e63b2e]">{module.risk_score}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>

            <div className="border-2 border-black bg-white p-5 shadow-brutal">
              <div className="flex items-center gap-2 border-b-2 border-black pb-2">
                <AlertTriangle className="h-4 w-4" />
                <h2 className="font-headline text-sm font-bold text-black">Recommended actions</h2>
              </div>
              <ul className="mt-3 flex flex-col gap-2">
                {selected.recommendations.map((item) => (
                  <li key={item.action} className="border border-black bg-[#faf7f2] p-2.5">
                    <p className="font-headline text-xs font-bold text-black">{item.action}</p>
                    <p className="mt-0.5 font-body text-[11px] text-[#555]">{item.rationale}</p>
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
