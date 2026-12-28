import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, ExternalLink, History, Link2, Search, Trash2, XCircle } from 'lucide-react';
import { ApiError, request } from '@/services/apiClient';
import { useAuth } from '@/contexts/AuthContext';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ConfirmDialog,
  DataTable,
  EmptyState,
  ErrorState,
  Field,
  Input,
  LoadingState,
  StatusBadge,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Textarea,
  useToast,
  type Column,
} from '@/components/ui';

interface Candidate {
  record_id: string;
  source_type?: string;
  title?: string;
  source_url?: string | null;
  score?: number | null;
  snippet?: string;
  duplicate_likelihood?: string;
  reasons?: string[];
}

interface CheckResult {
  query?: string;
  top_score?: number | null;
  likelihood?: string;
  candidates?: Candidate[];
  notes?: string[];
  diagnostics?: Record<string, unknown> | null;
}

interface DecisionRecord {
  id?: string;
  candidate_record_id?: string;
  candidate_title?: string | null;
  decision?: string;
  reviewer?: string;
  notes?: string | null;
  created_at?: string;
}

interface SearchHistoryItem {
  title: string;
  at: string;
}

type DecisionAction = 'CONFIRMED_DUPLICATE' | 'REJECTED' | 'RELATED';

interface DecisionOption {
  action: DecisionAction;
  label: string;
  confirmTitle: string;
  confirmDescription: string;
  variant: 'success' | 'danger' | 'primary';
}

const DECISION_OPTIONS: DecisionOption[] = [
  {
    action: 'CONFIRMED_DUPLICATE',
    label: 'Confirm duplicate',
    confirmTitle: 'Confirm duplicate?',
    confirmDescription:
      'This records a human CONFIRMED_DUPLICATE decision in the audit log. It does not close, link, or merge any issue.',
    variant: 'success',
  },
  {
    action: 'REJECTED',
    label: 'Not duplicate',
    confirmTitle: 'Mark as not duplicate?',
    confirmDescription:
      'This records a human REJECTED decision in the audit log. The candidate remains untouched.',
    variant: 'danger',
  },
  {
    action: 'RELATED',
    label: 'Needs human review',
    confirmTitle: 'Flag for human review?',
    confirmDescription:
      'The decision API only accepts CONFIRMED_DUPLICATE, REJECTED, or RELATED. This records RELATED with a human-review note so the relationship can be assessed later; nothing is closed or merged.',
    variant: 'primary',
  },
];

const HISTORY_KEY = 'buglens.duplicate-search-history';

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError
    ? `HTTP ${error.status}: ${error.message}`
    : error instanceof Error
      ? error.message
      : fallback;
}

function formatSimilarity(score: number | null | undefined): string {
  return typeof score === 'number' && Number.isFinite(score) ? `${Math.round(score * 100)}%` : '—';
}

function likelihoodTone(value?: string): 'success' | 'warning' | 'danger' | 'info' | 'neutral' {
  switch ((value ?? '').toLowerCase()) {
    case 'high': return 'danger';
    case 'medium': return 'warning';
    case 'low': return 'info';
    case 'unlikely': return 'neutral';
    default: return 'warning';
  }
}

function readHistory(): SearchHistoryItem[] {
  try {
    const raw: unknown = JSON.parse(window.localStorage.getItem(HISTORY_KEY) ?? '[]');
    if (!Array.isArray(raw)) return [];
    return raw.filter((item): item is SearchHistoryItem =>
      typeof item === 'object' && item !== null &&
      typeof (item as SearchHistoryItem).title === 'string' &&
      typeof (item as SearchHistoryItem).at === 'string'
    ).slice(0, 10);
  } catch {
    return [];
  }
}

function writeHistory(title: string): SearchHistoryItem[] {
  const next = [{ title, at: new Date().toISOString() }, ...readHistory().filter((item) => item.title !== title)].slice(0, 10);
  try {
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
  } catch {
    // Local history is optional; the check itself still works.
  }
  return next;
}

export function DuplicateDetectionPage() {
  const { session } = useAuth();
  const { toast } = useToast();
  const reviewer = session?.user?.display_name || session?.user?.email || 'unknown';

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [stackTrace, setStackTrace] = useState('');
  const [titleError, setTitleError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<CheckResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [decisionNote, setDecisionNote] = useState('');
  const [pendingDecision, setPendingDecision] = useState<{ candidate: Candidate; option: DecisionOption } | null>(null);
  const [savingDecision, setSavingDecision] = useState(false);
  const [decisionModalError, setDecisionModalError] = useState<string | null>(null);
  const [decisions, setDecisions] = useState<DecisionRecord[]>([]);
  const [decisionsLoading, setDecisionsLoading] = useState(true);
  const [decisionsError, setDecisionsError] = useState<string | null>(null);
  const [history, setHistory] = useState<SearchHistoryItem[]>(() => readHistory());

  const loadDecisions = useCallback(async () => {
    setDecisionsLoading(true);
    setDecisionsError(null);
    try {
      const response = await request<{ items?: DecisionRecord[] }>('/duplicates/decisions');
      setDecisions(Array.isArray(response.items) ? response.items : []);
    } catch (err) {
      setDecisions([]);
      setDecisionsError(
        `Decision history unavailable: ${errorMessage(err, 'The decision audit endpoint could not be reached.')} Duplicate checking remains available.`
      );
    } finally {
      setDecisionsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDecisions();
  }, [loadDecisions]);

  const candidates = result?.candidates ?? [];
  const selectedCandidate = selectedKey
    ? candidates.find((candidate, index) => `${candidate.record_id}-${index}` === selectedKey) ?? null
    : null;

  const runCheck = async () => {
    if (!title.trim()) {
      setTitleError('Enter a bug title before checking for duplicates.');
      return;
    }
    setTitleError(null);
    setError(null);
    // Clear previous candidates immediately so stale results are never shown for a new search.
    setResult(null);
    setSelectedKey(null);
    setLoading(true);
    try {
      const response = await request<CheckResult>('/duplicates/check', {
        method: 'POST',
        body: JSON.stringify({
          title: title.trim(),
          description,
          stack_trace: stackTrace,
          top_k: 8,
        }),
      });
      setResult(response);
      setHistory(writeHistory(title.trim()));
    } catch (err) {
      setError(errorMessage(err, 'Duplicate check failed.'));
    } finally {
      setLoading(false);
    }
  };

  const submitDecision = async () => {
    if (!pendingDecision) return;
    const { candidate, option } = pendingDecision;
    setSavingDecision(true);
    setDecisionModalError(null);
    const note = option.action === 'RELATED'
      ? 'Flagged as needing human review; recorded as RELATED (no automatic closure).'
      : decisionNote.trim() || 'Decision recorded from Duplicate Detection page';
    try {
      await request('/duplicates/decisions', {
        method: 'POST',
        body: JSON.stringify({
          candidate_record_id: candidate.record_id,
          candidate_title: candidate.title ?? null,
          decision: option.action,
          reviewer,
          notes: note,
        }),
      });
      toast('Decision recorded', 'success', `${option.label} · ${candidate.title || candidate.record_id}`);
      setPendingDecision(null);
      setDecisionNote('');
      await loadDecisions();
    } catch (err) {
      setDecisionModalError(errorMessage(err, 'Could not save this decision.'));
    } finally {
      setSavingDecision(false);
    }
  };

  const statusText = loading
    ? 'Checking historical issues for duplicates.'
    : error
      ? `Duplicate check failed: ${error}`
      : result
        ? `Duplicate check returned ${candidates.length} candidate${candidates.length === 1 ? '' : 's'}.`
        : '';

  const columns: Column<Candidate & { key: string }>[] = [
    {
      key: 'select',
      header: 'Select',
      render: (row) => (
        <input
          type="radio"
          name="duplicate-candidate"
          checked={selectedKey === row.key}
          onChange={() => setSelectedKey(row.key)}
          aria-label={`Select candidate ${row.title || row.record_id}`}
          className="h-3.5 w-3.5 accent-ink"
        />
      ),
    },
    {
      key: 'candidate',
      header: 'Issue',
      render: (row) => (
        <div className="min-w-[180px] max-w-xs">
          <div className="font-semibold text-ink">{row.title || row.record_id}</div>
          <div className="mt-1 flex flex-wrap items-center gap-1.5 font-mono text-[10px] text-ink-muted">
            <span>{row.record_id}</span>
            {row.source_type && <Badge tone="neutral">{row.source_type}</Badge>}
          </div>
        </div>
      ),
      sortValue: (row) => row.title ?? row.record_id,
    },
    {
      key: 'similarity',
      header: 'Similarity',
      render: (row) => (
        <div className="tabular-nums">
          <div className="font-semibold text-ink">{formatSimilarity(row.score)}</div>
          {typeof row.score === 'number' && <div className="font-mono text-[10px] text-ink-muted">score {row.score}</div>}
        </div>
      ),
      sortValue: (row) => row.score ?? null,
    },
    {
      key: 'likelihood',
      header: 'Confidence (likelihood)',
      render: (row) => (
        <Badge tone={likelihoodTone(row.duplicate_likelihood)}>{row.duplicate_likelihood || 'unknown'}</Badge>
      ),
      sortValue: (row) => row.duplicate_likelihood ?? '',
    },
    {
      key: 'evidence',
      header: 'Matching evidence',
      render: (row) => (
        <p className="max-w-xs whitespace-pre-line text-xs text-ink-secondary">
          {row.snippet || 'No snippet returned by the index.'}
        </p>
      ),
    },
    {
      key: 'reasons',
      header: 'Why they match',
      render: (row) => (
        row.reasons?.length ? (
          <ul className="max-w-xs list-disc space-y-0.5 pl-4 text-xs text-ink-secondary">
            {row.reasons.map((reason, index) => <li key={index}>{reason}</li>)}
          </ul>
        ) : <span className="text-ink-muted">No reasons returned.</span>
      ),
    },
    {
      key: 'original',
      header: 'Original issue',
      render: (row) => (
        <div className="space-y-1 font-mono text-[11px]">
          <div className="break-all text-ink">{row.record_id}</div>
          {row.source_url ? (
            <a
              href={row.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 font-sans text-xs font-semibold text-ink underline decoration-border-subtle underline-offset-2 hover:text-accent-green"
            >
              Open source <ExternalLink className="h-3 w-3" aria-hidden />
            </a>
          ) : (
            <span className="font-sans text-[11px] text-ink-muted">No source link provided</span>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 space-y-5 p-5 md:p-7">
      <PageHeader
        eyebrow="Triage / Duplicate detection"
        title="Duplicate Detection"
        actions={
          <Button variant="secondary" size="sm" onClick={() => void loadDecisions()} loading={decisionsLoading}>
            Refresh decisions
          </Button>
        }
      />

      <div role="status" aria-live="polite" className="sr-only">{statusText}</div>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(300px,1fr)]">
        <Card>
          <CardHeader>
            <CardTitle title="Check a bug report" subtitle="Similarity is evidence, not automatic duplicate closure." />
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(event) => { event.preventDefault(); void runCheck(); }}
              className="space-y-3"
              noValidate
            >
              <Field label="Bug title" required error={titleError ?? undefined} htmlFor="duplicate-title">
                <Input
                  id="duplicate-title"
                  value={title}
                  onChange={(event) => { setTitle(event.target.value); if (titleError) setTitleError(null); }}
                  placeholder="e.g. Worker crashes on empty queue"
                  aria-invalid={Boolean(titleError)}
                  aria-describedby={titleError ? 'duplicate-title-help' : undefined}
                  maxLength={500}
                />
              </Field>
              <Field label="Description" htmlFor="duplicate-description">
                <Textarea
                  id="duplicate-description"
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  placeholder="Symptoms, reproduction steps, expected behaviour"
                  rows={3}
                />
              </Field>
              <Field label="Stack trace / error (optional)" htmlFor="duplicate-stack">
                <Textarea
                  id="duplicate-stack"
                  value={stackTrace}
                  onChange={(event) => setStackTrace(event.target.value)}
                  placeholder="Paste an error or traceback if available"
                  rows={3}
                />
              </Field>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <Button type="submit" variant="success" loading={loading}>
                  <Search className="h-3.5 w-3.5" aria-hidden />
                  {loading ? 'Checking…' : 'Check duplicates'}
                </Button>
                <span className="text-xs text-ink-muted">Requires a human decision before any issue is marked duplicate.</span>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle title="Reviewer decisions (audit)" subtitle="Persisted decisions from /duplicates/decisions" />
            {!decisionsLoading && !decisionsError && (
              <Badge tone="neutral">{decisions.length} recorded</Badge>
            )}
          </CardHeader>
          <CardContent role="region" aria-label="Duplicate candidates" tabIndex={0} className="max-h-[360px] overflow-y-auto bl-scroll">
            {decisionsLoading && <LoadingState label="Loading decision history" rows={3} />}
            {!decisionsLoading && decisionsError && (
              <div className="space-y-2">
                <p className="text-xs font-semibold text-accent-red">Decision history unavailable</p>
                <ErrorState
                  message={decisionsError}
                  onRetry={() => void loadDecisions()}
                  className="p-3"
                />
              </div>
            )}
            {!decisionsLoading && !decisionsError && decisions.length === 0 && (
              <EmptyState title="No decisions recorded yet" body="Human decisions on candidates will appear here." />
            )}
            {!decisionsLoading && !decisionsError && decisions.length > 0 && (
              <ul className="space-y-2">
                {decisions.map((decision, index) => (
                  <li key={decision.id ?? `${decision.candidate_record_id ?? 'decision'}-${index}`} className="border border-border-subtle bg-bg-elevated/40 p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <StatusBadge status={decision.decision || 'UNKNOWN'} />
                      <span className="font-mono text-[10px] text-ink-muted">{decision.created_at || '—'}</span>
                    </div>
                    <p className="mt-2 text-xs font-medium text-ink">{decision.candidate_title || decision.candidate_record_id || 'Unknown candidate'}</p>
                    {decision.notes && <p className="mt-1 text-xs text-ink-secondary">{decision.notes}</p>}
                    <p className="mt-1 font-mono text-[10px] text-ink-muted">Reviewer: {decision.reviewer || 'unknown'}</p>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {history.length > 0 && (
        <Card>
          <CardContent className="flex flex-wrap items-center gap-2 py-3">
            <span className="inline-flex items-center gap-1.5 bl-label"><History className="h-3.5 w-3.5" aria-hidden />Local search history</span>
            {history.map((item) => (
              <button
                key={`${item.title}-${item.at}`}
                type="button"
                onClick={() => { setTitle(item.title); setTitleError(null); }}
                className="border border-border-subtle bg-white px-2 py-1 text-xs text-ink-secondary hover:border-ink hover:text-ink"
                title={`Reuse "${item.title}" (saved in this browser)`}
              >
                {item.title}
              </button>
            ))}
            <Button
              variant="ghost"
              size="xs"
              onClick={() => {
                try { window.localStorage.removeItem(HISTORY_KEY); } catch { /* optional */ }
                setHistory([]);
              }}
              className="ml-auto"
            >
              <Trash2 className="h-3 w-3" aria-hidden />Clear
            </Button>
          </CardContent>
        </Card>
      )}

      {error && <ErrorState code="DUPLICATE_CHECK_FAILED" message={error} onRetry={() => void runCheck()} />}

      {loading && (
        <Card>
          <CardHeader><CardTitle title="Searching historical issues" /></CardHeader>
          <CardContent><LoadingState label="Checking historical issues for duplicates" rows={4} /></CardContent>
        </Card>
      )}

      {!loading && result && (
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <Card>
              <CardContent className="py-3.5">
                <p className="bl-label">Overall likelihood</p>
                <div className="mt-2"><Badge tone={likelihoodTone(result.likelihood)}>{result.likelihood || 'unknown'}</Badge></div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="py-3.5">
                <p className="bl-label">Top similarity</p>
                <p className="mt-2 font-headline text-2xl font-extrabold text-ink tabular-nums">{formatSimilarity(result.top_score)}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="py-3.5">
                <p className="bl-label">Candidates returned</p>
                <p className="mt-2 font-headline text-2xl font-extrabold text-ink tabular-nums">{candidates.length}</p>
              </CardContent>
            </Card>
          </div>

          {result.likelihood === 'unknown' && (
            <div role="status" className="flex items-start gap-2 border border-[#d9b84a] bg-accent-yellow-soft px-4 py-3 text-xs text-ink">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#7a5000]" aria-hidden />
              <span>Index unavailable or degraded; this result is not evidence of no duplicate.</span>
            </div>
          )}

          <Card>
            <CardHeader>
              <CardTitle title="Candidate issues" subtitle="Select one candidate to compare and record a human decision." />
              {candidates.length > 0 && <Badge tone="neutral">{candidates.length} found</Badge>}
            </CardHeader>
            <CardContent className="p-0">
              {candidates.length === 0 ? (
                <div className="p-4">
                  <EmptyState
                    title="No candidates returned"
                    body={result.notes?.join(' ') || 'The current index returned no similar historical issues.'}
                  />
                </div>
              ) : (
                <DataTable
                  caption="Duplicate candidates with separately labelled similarity, confidence, evidence, reasoning, and original issue reference"
                  rows={candidates.map((candidate, index) => ({ ...candidate, key: `${candidate.record_id}-${index}` }))}
                  rowKey={(row) => row.key}
                  columns={columns}
                  onRowClick={(row) => setSelectedKey(row.key)}
                />
              )}
            </CardContent>
          </Card>

          {candidates.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle
                  title="Human decision"
                  subtitle="Decision controls act on the selected candidate. Nothing is closed or merged automatically."
                />
                {selectedCandidate && <Badge tone="info">Selected: {selectedCandidate.record_id}</Badge>}
              </CardHeader>
              <CardContent className="space-y-3">
                {selectedCandidate && (
                  <div className="border border-border-subtle bg-bg-elevated/40 p-3 text-xs">
                    <p className="bl-label">Selected candidate</p>
                    <p className="mt-1 font-semibold text-ink">{selectedCandidate.title || selectedCandidate.record_id}</p>
                    <p className="font-mono text-[11px] text-ink-muted">{selectedCandidate.record_id}</p>
                  </div>
                )}
                <Field label="Reviewer note (optional)" htmlFor="duplicate-decision-note">
                  <Input
                    id="duplicate-decision-note"
                    value={decisionNote}
                    onChange={(event) => setDecisionNote(event.target.value)}
                    placeholder="Context for the audit log"
                    maxLength={500}
                    disabled={loading || !selectedCandidate}
                  />
                </Field>
                <div className="flex flex-wrap gap-2">
                  {DECISION_OPTIONS.map((option) => (
                    <Button
                      key={option.action}
                      variant={option.variant}
                      size="sm"
                      disabled={loading || !selectedCandidate || savingDecision}
                      onClick={() => { setDecisionModalError(null); setPendingDecision({ candidate: selectedCandidate!, option }); }}
                    >
                      {option.action === 'CONFIRMED_DUPLICATE' && <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />}
                      {option.action === 'REJECTED' && <XCircle className="h-3.5 w-3.5" aria-hidden />}
                      {option.action === 'RELATED' && <Link2 className="h-3.5 w-3.5" aria-hidden />}
                      {option.label}
                    </Button>
                  ))}
                </div>
                <p className="text-xs text-ink-muted">
                  Reviewer recorded in the audit log: <span className="font-mono text-ink">{reviewer}</span>
                </p>
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader><CardTitle title="Comparison and retrieval notes" /></CardHeader>
            <CardContent>
              <Tabs defaultValue="comparison">
                <TabsList>
                  <TabsTrigger value="comparison">Side-by-side comparison</TabsTrigger>
                  <TabsTrigger value="notes">Retrieval notes</TabsTrigger>
                </TabsList>
                <TabsContent value="comparison">
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="border border-border-subtle bg-bg-elevated/30 p-4">
                      <p className="bl-label">Submitted bug (your report)</p>
                      <h3 className="mt-2 font-headline text-sm font-bold text-ink">{title.trim() || '—'}</h3>
                      <div className="mt-3 space-y-2 text-xs">
                        <div>
                          <p className="bl-label">Description</p>
                          <p className="mt-1 whitespace-pre-line text-ink-secondary">{description || 'No description provided.'}</p>
                        </div>
                        <div>
                          <p className="bl-label">Stack trace / error</p>
                          <pre className="mt-1 max-h-40 overflow-auto border border-border-subtle bg-white p-2 font-mono text-[11px] whitespace-pre-wrap text-ink-secondary">
                            {stackTrace || 'No stack trace provided.'}
                          </pre>
                        </div>
                      </div>
                    </div>
                    <div className="border border-border-subtle bg-bg-elevated/30 p-4">
                      <p className="bl-label">Candidate (historical issue)</p>
                      {selectedCandidate ? (
                        <>
                          <h3 className="mt-2 font-headline text-sm font-bold text-ink">{selectedCandidate.title || selectedCandidate.record_id}</h3>
                          <div className="mt-1 flex flex-wrap items-center gap-2 font-mono text-[11px] text-ink-muted">
                            <span>{selectedCandidate.record_id}</span>
                            {selectedCandidate.source_type && <Badge tone="neutral">{selectedCandidate.source_type}</Badge>}
                            {selectedCandidate.source_url && (
                              <a
                                href={selectedCandidate.source_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1 font-sans text-xs font-semibold text-ink underline hover:text-accent-green"
                              >
                                Original issue <ExternalLink className="h-3 w-3" aria-hidden />
                              </a>
                            )}
                          </div>
                          <div className="mt-3 grid grid-cols-2 gap-2">
                            <div className="border border-border-subtle bg-white p-2">
                              <p className="bl-label">Similarity</p>
                              <p className="mt-1 font-semibold text-ink tabular-nums">{formatSimilarity(selectedCandidate.score)}</p>
                            </div>
                            <div className="border border-border-subtle bg-white p-2">
                              <p className="bl-label">Confidence (likelihood)</p>
                              <div className="mt-1"><Badge tone={likelihoodTone(selectedCandidate.duplicate_likelihood)}>{selectedCandidate.duplicate_likelihood || 'unknown'}</Badge></div>
                            </div>
                          </div>
                          <div className="mt-3 space-y-2 text-xs">
                            <div>
                              <p className="bl-label">Matching evidence</p>
                              <p className="mt-1 whitespace-pre-line text-ink-secondary">{selectedCandidate.snippet || 'No snippet returned by the index.'}</p>
                            </div>
                            <div>
                              <p className="bl-label">Why they match</p>
                              {selectedCandidate.reasons?.length ? (
                                <ul className="mt-1 list-disc space-y-0.5 pl-4 text-ink-secondary">
                                  {selectedCandidate.reasons.map((reason, index) => <li key={index}>{reason}</li>)}
                                </ul>
                              ) : <p className="mt-1 text-ink-muted">No reasons returned.</p>}
                            </div>
                          </div>
                        </>
                      ) : (
                        <p className="mt-2 text-xs text-ink-muted">Select a candidate from the table to compare it with your report.</p>
                      )}
                    </div>
                  </div>
                </TabsContent>
                <TabsContent value="notes">
                  {result.notes?.length ? (
                    <ul className="list-disc space-y-1 pl-5 text-xs text-ink-secondary">
                      {result.notes.map((note, index) => <li key={index}>{note}</li>)}
                    </ul>
                  ) : <p className="text-xs text-ink-muted">No retrieval notes returned.</p>}
                  {result.diagnostics && Object.keys(result.diagnostics).length > 0 && (
                    <dl className="mt-3 grid gap-2 border-t border-border-subtle pt-3 sm:grid-cols-2">
                      {Object.entries(result.diagnostics).map(([key, value]) => (
                        <div key={key} className="border border-border-subtle bg-bg-elevated/30 p-2">
                          <dt className="bl-label">{key.replace(/_/g, ' ')}</dt>
                          <dd className="mt-1 break-all font-mono text-[11px] text-ink-secondary">
                            {typeof value === 'string' ? value : JSON.stringify(value)}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  )}
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingDecision)}
        onOpenChange={(open) => { if (!open && !savingDecision) { setPendingDecision(null); setDecisionModalError(null); } }}
        title={pendingDecision?.option.confirmTitle ?? 'Confirm decision'}
        description={
          <div className="space-y-2">
            <p>{pendingDecision?.option.confirmDescription}</p>
            {pendingDecision && (
              <dl className="border border-border-subtle bg-bg-elevated/40 p-3 font-mono text-[11px]">
                <div className="flex justify-between gap-2"><dt className="text-ink-muted">Candidate</dt><dd className="text-right text-ink">{pendingDecision.candidate.title || pendingDecision.candidate.record_id}</dd></div>
                <div className="flex justify-between gap-2"><dt className="text-ink-muted">Record</dt><dd className="text-right text-ink">{pendingDecision.candidate.record_id}</dd></div>
                <div className="flex justify-between gap-2"><dt className="text-ink-muted">Decision</dt><dd className="text-right text-ink">{pendingDecision.option.action}</dd></div>
                <div className="flex justify-between gap-2"><dt className="text-ink-muted">Reviewer</dt><dd className="text-right text-ink">{reviewer}</dd></div>
              </dl>
            )}
            {decisionModalError && <p role="alert" className="font-medium text-accent-red">{decisionModalError}</p>}
          </div>
        }
        confirmLabel={pendingDecision?.option.label ?? 'Confirm'}
        variant={pendingDecision?.option.variant ?? 'primary'}
        loading={savingDecision}
        onConfirm={() => void submitDecision()}
      />
    </div>
  );
}
