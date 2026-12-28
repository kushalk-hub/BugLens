import { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Bug, CheckCircle2, RefreshCw, XCircle } from 'lucide-react';
import { request, ApiError } from '@/services/apiClient';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
  DataTable,
  EmptyState,
  ErrorState,
  Field,
  Input,
  LoadingState,
  MetricCard,
  SectionHeading,
  Select,
} from '@/components/ui';
import type { Column } from '@/components/ui';
import { cn } from '@/lib/utils';

// Backend JSON payloads are loosely typed; access is guarded at the call site.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyObj = Record<string, any>;
type Tone = 'neutral' | 'success' | 'danger' | 'warning' | 'info' | 'running';

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  return JSON.stringify(value);
}

function httpTone(status: unknown): Tone {
  const code = Number(status);
  if (!Number.isFinite(code) || code === 0) return 'neutral';
  if (code >= 500) return 'danger';
  if (code >= 400) return 'warning';
  if (code >= 200 && code < 300) return 'success';
  return 'neutral';
}

function likelihoodTone(likelihood: unknown): Tone {
  const value = String(likelihood ?? '').toLowerCase();
  if (['high', 'very high', 'certain'].includes(value)) return 'danger';
  if (['medium', 'possible', 'likely', 'moderate'].includes(value)) return 'warning';
  if (['low', 'unlikely', 'none'].includes(value)) return 'success';
  return 'neutral';
}

function detailPairs(body: unknown): Array<[string, string]> {
  if (body === null || body === undefined) return [];
  if (typeof body !== 'object') return [['Response', String(body)]];
  return Object.entries(body as AnyObj).map(([key, value]) => [key, displayValue(value)]);
}

function InfoCell({ label, value, mono = false }: { label: string; value: unknown; mono?: boolean }) {
  return (
    <div className="border border-border-subtle bg-bg-elevated/40 px-3 py-2">
      <div className="bl-label">{label}</div>
      <div className={cn('mt-1 break-words text-xs text-ink', mono && 'font-mono')}>
        {displayValue(value)}
      </div>
    </div>
  );
}

export function CrashTestingPage() {
  const [data, setData] = useState<AnyObj | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AnyObj | null>(null);
  const [query, setQuery] = useState('');
  const [outcome, setOutcome] = useState<'all' | 'failure' | 'control'>('all');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const r = await request<AnyObj>('/crash-testing/results');
      setData(r);
      setSelected(r?.results?.length ? r.results[0] : null);
    } catch (e: unknown) {
      setError(
        e instanceof ApiError ? e.message : e instanceof Error ? e.message : 'Failed to load crash test results'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const results = useMemo(() => (Array.isArray(data?.results) ? (data.results as AnyObj[]) : []), [data]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return results.filter((r) => {
      if (outcome === 'failure' && r.failure_detected !== true) return false;
      if (outcome === 'control' && r.failure_detected === true) return false;
      if (!q) return true;
      const haystack = [
        r.scenario_id,
        r.title,
        r.category,
        r.endpoint,
        r.expected,
        r.actual_status_code,
        displayValue(r.actual_body ?? r.actual_error),
      ]
        .map((v) => String(v ?? '').toLowerCase())
        .join(' ');
      return haystack.includes(q);
    });
  }, [results, query, outcome]);

  const columns: Column<AnyObj>[] = [
    {
      key: 'scenario_id',
      header: 'ID',
      sortValue: (r) => String(r.scenario_id ?? ''),
      render: (r) => <span className="font-mono font-bold text-ink">{displayValue(r.scenario_id)}</span>,
    },
    {
      key: 'title',
      header: 'Scenario',
      sortValue: (r) => String(r.title ?? r.category ?? ''),
      render: (r) => (
        <div className="min-w-0 max-w-xs">
          <div className="truncate font-medium text-ink">{r.title || r.category || '—'}</div>
          {r.endpoint && <div className="truncate font-mono text-[11px] text-ink-muted">{r.endpoint}</div>}
        </div>
      ),
    },
    {
      key: 'http',
      header: 'HTTP',
      sortValue: (r) => (r.actual_status_code == null ? null : Number(r.actual_status_code)),
      render: (r) => <Badge tone={httpTone(r.actual_status_code)}>{displayValue(r.actual_status_code)}</Badge>,
    },
    {
      key: 'duplicate',
      header: 'Duplicate',
      sortValue: (r) => String(r.buglens_duplicate_check?.likelihood ?? ''),
      render: (r) => (
        <Badge tone={likelihoodTone(r.buglens_duplicate_check?.likelihood)}>
          {displayValue(r.buglens_duplicate_check?.likelihood)}
        </Badge>
      ),
    },
    {
      key: 'investigation',
      header: 'Investigation',
      render: (r) =>
        r.buglens_investigation?.investigation_id ? (
          <span className="font-mono text-[11px] font-semibold text-accent-green">created</span>
        ) : (
          <span className="text-ink-muted">no</span>
        ),
    },
    {
      key: 'failure',
      header: 'Outcome',
      sortValue: (r) => (r.failure_detected === true ? 1 : 0),
      render: (r) =>
        r.failure_detected === true ? (
          <Badge tone="danger">Failure</Badge>
        ) : (
          <Badge tone="success">Control</Badge>
        ),
    },
  ];

  const duplicate = selected?.buglens_duplicate_check;
  const investigation = selected?.buglens_investigation;
  const bodyPairs = detailPairs(selected?.actual_body ?? selected?.actual_error);

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 space-y-5 p-5 md:p-8">
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-border-subtle pb-4">
        <div>
          <p className="bl-label">BugLens / Crash Testing</p>
          <h1 className="mt-1 flex items-center gap-2 font-headline text-2xl font-extrabold tracking-tight text-ink">
            <Bug className="h-5 w-5 text-accent-green" />
            Crash Testing
          </h1>
          <p className="mt-1 max-w-2xl text-xs text-ink-muted">
            Real CrashLab failures submitted to BugLens over HTTP. This view serves a generated
            report artifact, not live telemetry.
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={load} disabled={loading}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </Button>
      </div>

      <Card>
        <CardContent className="flex items-start gap-2.5 py-3">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-ink" />
          <p className="text-xs text-ink-secondary">
            <span className="font-bold text-ink">Static artifact disclaimer:</span>{' '}
            <code className="font-mono text-[11px]">GET /crash-testing/results</code> reads a saved
            JSON report produced by the validation script. Values below reflect that report at its
            generation time, not a live investigation feed.
          </p>
        </CardContent>
      </Card>

      {error && <ErrorState code="Crash report unavailable" message={error} onRetry={load} />}

      {loading && (
        <Card>
          <CardContent>
            <LoadingState label="Loading crash test results…" rows={5} />
          </CardContent>
        </Card>
      )}

      {!loading && data?.available === false && (
        <Card>
          <CardContent className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-ink" />
              <div className="text-xs text-ink-secondary">
                <p className="font-semibold text-ink">No crash test results available</p>
                <p className="mt-0.5">{data.message}</p>
              </div>
            </div>
            <code className="shrink-0 border border-border-subtle bg-bg-elevated/60 px-2.5 py-1.5 font-mono text-[11px] text-ink">
              python scripts/run_live_crashlab_validation.py
            </code>
          </CardContent>
        </Card>
      )}

      {!loading && !error && data && results.length > 0 && (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">
            <MetricCard label="Total scenarios" value={displayValue(data.total_scenarios ?? results.length)} />
            <MetricCard
              label="Failures detected"
              value={displayValue(data.failures_detected ?? data.reproduced_failures ?? '—')}
              tone="danger"
            />
            <MetricCard
              label="Investigations created"
              value={displayValue(data.investigations_created ?? '—')}
              tone="success"
            />
            <MetricCard
              label="Duplicate checks"
              value={displayValue(data.duplicate_checks_with_response ?? data.duplicate_checks_run ?? '—')}
              tone="accent"
            />
            <MetricCard
              label="Observability mode"
              value={displayValue(data.observability_mode || 'n/a')}
              hint="Reported in the artifact"
            />
          </div>

          <Card>
            <CardFooter className="font-mono text-[11px] text-ink-muted">
              <span>Artifact mode: {displayValue(data.mode || 'report')}</span>
              <span>Source: {displayValue(data._source_file)}</span>
              <span>Generated: {displayValue(data.generated_at)}</span>
            </CardFooter>
          </Card>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
            <Card>
              <CardHeader>
                <CardTitle title="Scenarios" subtitle="Select a row to inspect the recorded response and BugLens checks." />
                <Badge tone="neutral">{filtered.length} shown</Badge>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-[minmax(0,1fr)_auto]">
                  <Field label="Search scenarios" htmlFor="crash-search">
                    <Input
                      id="crash-search"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder="ID, title, category, endpoint, status…"
                    />
                  </Field>
                  <Field label="Outcome" htmlFor="crash-outcome">
                    <Select
                      id="crash-outcome"
                      value={outcome}
                      onChange={(e) => setOutcome(e.target.value as 'all' | 'failure' | 'control')}
                    >
                      <option value="all">All outcomes</option>
                      <option value="failure">Failures detected</option>
                      <option value="control">Control cases</option>
                    </Select>
                  </Field>
                </div>

                {filtered.length === 0 ? (
                  <EmptyState
                    title="No scenarios match these filters"
                    body="Clear the search or outcome filter to see all scenarios in this report."
                    action={
                      <Button variant="secondary" size="sm" onClick={() => { setQuery(''); setOutcome('all'); }}>
                        Clear filters
                      </Button>
                    }
                  />
                ) : (
                  <DataTable
                    rows={filtered}
                    columns={columns}
                    rowKey={(r) => `${displayValue(r.scenario_id)}-${displayValue(r.endpoint)}`}
                    onRowClick={(r) => setSelected(r)}
                    caption="Crash test scenarios; select a row using mouse or keyboard to inspect its details."
                    empty={<EmptyState title="No scenarios in this report" />}
                    className="max-h-[540px]"
                  />
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle
                  title="Scenario detail"
                  subtitle={
                    selected
                      ? `${displayValue(selected.scenario_id)} — ${displayValue(selected.title || selected.category)}`
                      : 'Select a scenario from the table'
                  }
                />
                {selected &&
                  (selected.failure_detected === true ? (
                    <Badge tone="danger">Failure detected</Badge>
                  ) : (
                    <Badge tone="success">No failure / control</Badge>
                  ))}
              </CardHeader>
              <CardContent className="space-y-4">
                {selected ? (
                  <>
                    <div className="grid grid-cols-2 gap-2">
                      <InfoCell label="Category" value={selected.category} />
                      <InfoCell label="Endpoint" value={selected.endpoint} mono />
                      <InfoCell label="Expected" value={selected.expected} />
                      <InfoCell label="Actual HTTP" value={selected.actual_status_code} mono />
                      {selected.elapsed_ms != null && (
                        <InfoCell label="Elapsed (ms)" value={selected.elapsed_ms} mono />
                      )}
                      {selected.failure_detected !== undefined && (
                        <InfoCell label="Failure detected" value={selected.failure_detected ? 'yes' : 'no'} />
                      )}
                    </div>

                    <div>
                      <p className="bl-label mb-1.5">Actual error / response</p>
                      {bodyPairs.length > 0 ? (
                        <div className="divide-y divide-border-muted border border-border-subtle bg-white">
                          {bodyPairs.map(([key, value]) => (
                            <div key={key} className="flex flex-wrap items-baseline gap-2 px-3 py-1.5 text-xs">
                              <span className="font-mono font-bold text-ink-muted">{key}</span>
                              <span className="break-all font-mono text-ink-secondary">{value}</span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="border border-border-subtle bg-bg-elevated/40 px-3 py-2 text-xs text-ink-muted">
                          No response body recorded in this artifact.
                        </p>
                      )}
                    </div>

                    <div>
                      <div className="mb-1.5 flex flex-wrap items-center gap-2">
                        <p className="bl-label">BugLens duplicate check</p>
                        <Badge tone={likelihoodTone(duplicate?.likelihood)}>
                          {displayValue(duplicate?.likelihood)}
                        </Badge>
                      </div>
                      {duplicate ? (
                        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                          <InfoCell label="Duplicate likely" value={displayValue(duplicate.duplicate_likely)} />
                          <InfoCell label="Candidates" value={displayValue(duplicate.candidate_count)} mono />
                          <InfoCell label="HTTP status" value={displayValue(duplicate.http_status)} mono />
                          {Array.isArray(duplicate.notes) && duplicate.notes.length > 0 && (
                            <div className="col-span-full border border-border-subtle bg-bg-elevated/40 px-3 py-2">
                              <div className="bl-label">Notes</div>
                              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-ink-secondary">
                                {duplicate.notes.map((note: unknown, i: number) => (
                                  <li key={i}>{String(note)}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      ) : (
                        <p className="text-xs text-ink-muted">No duplicate check recorded.</p>
                      )}
                    </div>

                    <div>
                      <p className="bl-label mb-1.5">BugLens investigation</p>
                      {investigation ? (
                        <div className="grid grid-cols-2 gap-2">
                          <div className="col-span-full">
                            <InfoCell label="Investigation ID" value={investigation.investigation_id} mono />
                          </div>
                          <InfoCell
                            label="Status"
                            value={investigation.polled_status ?? investigation.initial_status ?? investigation.status}
                          />
                          <InfoCell
                            label="HTTP status"
                            value={investigation.create_http_status ?? investigation.http_status}
                            mono
                          />
                          {investigation.report_summary?.body && (
                            <div className="col-span-full">
                              <InfoCell label="Report summary" value={investigation.report_summary.body} mono />
                            </div>
                          )}
                        </div>
                      ) : (
                        <p className="text-xs text-ink-muted">No investigation recorded.</p>
                      )}
                    </div>

                    <div className="flex items-center gap-2 border-t border-border-subtle pt-3 text-xs">
                      {selected.failure_detected === true ? (
                        <>
                          <XCircle className="h-4 w-4 text-accent-red" />
                          <span className="font-semibold text-accent-red">Failure detected</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 className="h-4 w-4 text-accent-green" />
                          <span className="font-semibold text-accent-green">No failure / control case</span>
                        </>
                      )}
                    </div>
                  </>
                ) : (
                  <SectionHeading title="No scenario selected" description="Choose a scenario row to view its recorded details." />
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {!loading && !error && data && data.available !== false && results.length === 0 && (
        <EmptyState
          title="No scenarios in this report"
          body="The generated artifact contains no scenario results yet."
          action={
            <Button variant="secondary" size="sm" onClick={load}>
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </Button>
          }
        />
      )}
    </div>
  );
}
