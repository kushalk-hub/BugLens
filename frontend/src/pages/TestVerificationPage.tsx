import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError } from '@/services/apiClient';
import { getRecentInvestigations, getReport, type RecentInvestigation } from '@/services/investigations';
import {
  createDraftPR,
  getImpact,
  proposePatch,
  recordReview,
  verifyInvestigation,
  type DraftPRResponse,
  type ImpactAnalysisResponse,
  type PatchProposalResponse,
  type ReviewDecisionResponse,
  type TestRunRecord,
  type VerificationResponse,
} from '@/services/verification';
import type { ReportResponse } from '@/types';
import { useAuth } from '@/contexts/AuthContext';
import { PageHeader } from '@/components/light/Panels';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
  ConfirmDialog,
  DataTable,
  EmptyState,
  ErrorState,
  Field,
  Input,
  LoadingState,
  Select,
  StatusBadge,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Textarea,
  useToast,
  type Column,
} from '@/components/ui';

function message(error: unknown): string {
  return error instanceof ApiError
    ? `HTTP ${error.status}: ${error.message}`
    : error instanceof Error
      ? error.message
      : String(error);
}

function formatDuration(ms: number | null | undefined): string {
  if (typeof ms !== 'number' || !Number.isFinite(ms)) return '—';
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)}s`;
  return `${Math.floor(ms / 60_000)}m ${Math.round((ms % 60_000) / 1000)}s`;
}

interface DiffLine {
  kind: 'add' | 'remove' | 'context' | 'header' | 'meta';
  text: string;
  oldLine: number | null;
  newLine: number | null;
}

function parseUnifiedDiff(diff: string): DiffLine[] {
  let oldLine = 0;
  let newLine = 0;
  return diff.replace(/\r\n/g, '\n').split('\n').map((text): DiffLine => {
    if (text.startsWith('@@')) {
      const match = /@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(text);
      if (match) {
        oldLine = Number(match[1]);
        newLine = Number(match[2]);
      }
      return { kind: 'header', text, oldLine: null, newLine: null };
    }
    if (text.startsWith('diff --git') || text.startsWith('---') || text.startsWith('+++') || text.startsWith('index ')) {
      return { kind: 'meta', text, oldLine: null, newLine: null };
    }
    if (text.startsWith('+')) {
      const line: DiffLine = { kind: 'add', text: text.slice(1), oldLine: null, newLine };
      newLine += 1;
      return line;
    }
    if (text.startsWith('-')) {
      const line: DiffLine = { kind: 'remove', text: text.slice(1), oldLine, newLine: null };
      oldLine += 1;
      return line;
    }
    if (text.startsWith(' ')) {
      const line: DiffLine = { kind: 'context', text: text.slice(1), oldLine, newLine };
      oldLine += 1;
      newLine += 1;
      return line;
    }
    return { kind: 'context', text, oldLine: null, newLine: null };
  });
}

function changedFilesFromDiff(diff: string): string[] {
  return diff.split('\n')
    .filter((line) => line.startsWith('diff --git '))
    .map((line) => {
      const match = /^diff --git a\/(.*) b\/(.*)$/.exec(line);
      return match ? match[2] : line.replace(/^diff --git /, '');
    });
}

type PendingAction = 'approve' | 'reject' | 'draft-pr' | null;

const CONFIRM_COPY: Record<Exclude<PendingAction, null>, { title: string; description: string; label: string; variant: 'success' | 'danger' | 'primary' }> = {
  approve: {
    title: 'Record human approval?',
    description: 'This records an explicit APPROVED human review decision via POST /review. Approval does not apply a patch or merge any code.',
    label: 'Approve',
    variant: 'success',
  },
  reject: {
    title: 'Record human rejection?',
    description: 'This records an explicit REJECTED human review decision via POST /review. No patch is applied or merged.',
    label: 'Reject',
    variant: 'danger',
  },
  'draft-pr': {
    title: 'Create a Draft PR?',
    description: 'The backend will attempt to open a draft pull request. A Draft PR does NOT merge changes — human review and merge remain mandatory. The backend may decline if repository or GitHub prerequisites are missing.',
    label: 'Create draft PR',
    variant: 'primary',
  },
};

export function TestVerificationPage() {
  const { activeProject } = useAuth();
  const { toast } = useToast();
  const [items, setItems] = useState<RecentInvestigation[]>([]);
  const [selectedId, setSelectedId] = useState('');
  const [loadingList, setLoadingList] = useState(true);
  const [listError, setListError] = useState<string | null>(null);
  const [busyActions, setBusyActions] = useState<string[]>([]);
  const [actionError, setActionError] = useState<string | null>(null);
  const [pendingAction, setPendingAction] = useState<PendingAction>(null);

  const [report, setReport] = useState<ReportResponse | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);
  const [impact, setImpact] = useState<ImpactAnalysisResponse | null>(null);
  const [loadingImpact, setLoadingImpact] = useState(false);
  const [impactError, setImpactError] = useState<string | null>(null);

  const [proposal, setProposal] = useState<PatchProposalResponse | null>(null);
  const [verification, setVerification] = useState<VerificationResponse | null>(null);
  const [review, setReview] = useState<ReviewDecisionResponse | null>(null);
  const [draftPR, setDraftPR] = useState<DraftPRResponse | null>(null);
  const [command, setCommand] = useState('');
  const [targetRepo, setTargetRepo] = useState('');
  const [notes, setNotes] = useState('');

  const loadList = useCallback(async () => {
    setLoadingList(true);
    setListError(null);
    try {
      const list = await getRecentInvestigations(activeProject?.id);
      setItems(list);
      setSelectedId((current) => current && list.some((item) => item.id === current) ? current : (list[0]?.id ?? ''));
    } catch (err) {
      setListError(message(err));
    } finally {
      setLoadingList(false);
    }
  }, [activeProject?.id]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  const loadReport = useCallback(async (id: string) => {
    setLoadingReport(true);
    setReportError(null);
    try {
      setReport(await getReport(id));
    } catch (err) {
      setReport(null);
      setReportError(message(err));
    } finally {
      setLoadingReport(false);
    }
  }, []);

  const loadImpact = useCallback(async (id: string) => {
    setLoadingImpact(true);
    setImpactError(null);
    try {
      setImpact(await getImpact(id));
    } catch (err) {
      setImpact(null);
      setImpactError(message(err));
    } finally {
      setLoadingImpact(false);
    }
  }, []);

  useEffect(() => {
    setReport(null);
    setImpact(null);
    setProposal(null);
    setVerification(null);
    setReview(null);
    setDraftPR(null);
    setReportError(null);
    setImpactError(null);
    setActionError(null);
    if (!selectedId) return;
    // Each panel owns its own loading and error state; no silent allSettled failures.
    void loadReport(selectedId);
    void loadImpact(selectedId);
  }, [selectedId, loadReport, loadImpact]);

  const run = async (name: string, fn: () => Promise<void>) => {
    setBusyActions((prev) => [...prev, name]);
    setActionError(null);
    try {
      await fn();
    } catch (err) {
      const msg = message(err);
      setActionError(msg);
      toast('Verification action failed', 'error', msg);
    } finally {
      setBusyActions((prev) => prev.filter((action) => action !== name));
    }
  };

  const confirmAction = async () => {
    if (!pendingAction || !selectedId) return;
    const action = pendingAction;
    setPendingAction(null);
    if (action === 'approve') {
      await run('review-approve', async () => {
        setReview(await recordReview(selectedId, {
          decision: 'APPROVED',
          notes: notes.trim() || 'Approved manually in Fix Verification',
        }));
        toast('Human approval recorded', 'success', 'No automatic merge is performed.');
      });
    } else if (action === 'reject') {
      await run('review-reject', async () => {
        setReview(await recordReview(selectedId, {
          decision: 'REJECTED',
          notes: notes.trim() || 'Rejected manually in Fix Verification',
        }));
        toast('Human rejection recorded', 'info', 'No patch was applied or merged.');
      });
    } else {
      await run('draft-pr', async () => {
        const body = targetRepo.trim() ? { target_repo: targetRepo.trim() } : {};
        const pr = await createDraftPR(selectedId, body);
        setDraftPR(pr);
        toast('Draft PR requested', 'success', 'A draft PR does not merge anything.');
      });
    }
  };

  const changedFiles = proposal?.files_changed?.length
    ? proposal.files_changed
    : changedFilesFromDiff(proposal?.diff ?? '');

  const reportTestColumns: Column<ReportResponse['test_runs'][number]>[] = [
    { key: 'command', header: 'Command', render: (run) => <span className="font-mono text-[11px] text-ink">{run.command}</span> },
    { key: 'outcome', header: 'Outcome', render: (run) => <StatusBadge status={run.outcome} /> },
    { key: 'passed', header: 'Passed', render: (run) => <span className="tabular-nums">{run.passed ?? '—'}</span> },
    { key: 'failed', header: 'Failed', render: (run) => <span className="tabular-nums">{run.failed ?? '—'}</span> },
    { key: 'skipped', header: 'Skipped', render: (run) => <span className="tabular-nums">{run.skipped ?? '—'}</span> },
    { key: 'duration', header: 'Duration', render: (run) => formatDuration(run.duration_ms) },
    { key: 'error', header: 'Error', render: (run) => <span className="text-xs text-ink-secondary">{run.error || '—'}</span> },
  ];

  const locationColumns: Column<ReportResponse['code_locations'][number]>[] = [
    { key: 'file', header: 'File', render: (loc) => <span className="font-mono text-[11px] text-ink">{loc.file_path}</span> },
    { key: 'symbol', header: 'Symbol', render: (loc) => <span className="font-mono text-[11px]">{loc.symbol || '—'}</span> },
    { key: 'lines', header: 'Lines', render: (loc) => loc.start_line != null ? `${loc.start_line}${loc.end_line != null ? `–${loc.end_line}` : ''}` : '—' },
    { key: 'reason', header: 'Reason', render: (loc) => <span className="text-xs text-ink-secondary">{loc.reason}</span> },
  ];

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 space-y-5 p-5 md:p-7">
      <PageHeader
        eyebrow="Verify & Release"
        title="Fix Verification"
        actions={<Badge tone="warning">Human review mandatory · No auto-merge</Badge>}
      />

      <div role="status" aria-live="polite" className="text-xs text-ink-muted">
        {busyActions.length ? `Running: ${busyActions.join(', ')}…` : ''}
      </div>

      <Card>
        <CardContent className="flex flex-wrap items-end gap-3 py-4">
          <Field label="Investigation" htmlFor="verify-investigation" className="min-w-[280px] flex-1">
            {loadingList ? (
              <LoadingState label="Loading investigations" rows={1} />
            ) : (
              <Select
                id="verify-investigation"
                value={selectedId}
                onChange={(event) => setSelectedId(event.target.value)}
                disabled={items.length === 0}
              >
                <option value="">{items.length ? 'Select investigation' : 'No investigations available'}</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>{item.title} ({item.id.slice(0, 8)})</option>
                ))}
              </Select>
            )}
          </Field>
          {listError && <ErrorState message={`Could not load investigations: ${listError}`} onRetry={() => void loadList()} className="w-full" />}
        </CardContent>
      </Card>

      {actionError && <ErrorState code="ACTION_FAILED" message={actionError} />}

      {!selectedId && !loadingList && (
        <EmptyState
          title="No investigation selected"
          body="Submit a bug to run impact analysis and fix verification."
          action={<Button variant="primary" asChild><Link to="/submit">Submit a bug</Link></Button>}
        />
      )}

      {selectedId && (
        <div className="grid gap-4 xl:grid-cols-[300px_minmax(0,1fr)]">
          <aside className="space-y-4">
            <Card>
              <CardHeader><CardTitle title="Workflow actions" subtitle="Each action reports its own progress." /></CardHeader>
              <CardContent className="space-y-2">
                <ActionButton
                  label="Load impact analysis"
                  busy={busyActions.includes('impact')}
                  onClick={() => void run('impact', async () => {
                    setImpact(await getImpact(selectedId));
                    toast('Impact analysis loaded', 'info', 'From the indexed code graph.');
                  })}
                />
                <ActionButton
                  label="Generate patch proposal"
                  busy={busyActions.includes('propose')}
                  onClick={() => void run('propose', async () => {
                    const proposed = await proposePatch(selectedId, {});
                    setProposal(proposed);
                    toast('Patch proposal generated', 'info', `${proposed.agent_runtime} · Not applied to any repository.`);
                  })}
                />
                <ActionButton
                  label="Verify candidate fix"
                  primary
                  busy={busyActions.includes('verify')}
                  onClick={() => void run('verify', async () => {
                    const body: { candidate_patch?: string; command?: string } = {};
                    if (proposal?.diff) body.candidate_patch = proposal.diff;
                    if (command.trim()) body.command = command.trim();
                    const result = await verifyInvestigation(selectedId, body);
                    setVerification(result);
                    toast('Verification finished', result.verdict === 'VERIFIED' ? 'success' : 'info', `Verdict: ${result.verdict}`);
                  })}
                />
                <ActionButton
                  label="Approve recommendation"
                  busy={busyActions.includes('review-approve')}
                  onClick={() => setPendingAction('approve')}
                />
                <ActionButton
                  label="Reject recommendation"
                  busy={busyActions.includes('review-reject')}
                  onClick={() => setPendingAction('reject')}
                />
                <ActionButton
                  label="Create draft PR"
                  busy={busyActions.includes('draft-pr')}
                  onClick={() => setPendingAction('draft-pr')}
                />
              </CardContent>
              <CardFooter className="flex-col items-start gap-2 text-xs text-ink-secondary">
                <Field label="Reviewer notes (optional)" htmlFor="verify-review-notes">
                  <Textarea
                    id="verify-review-notes"
                    rows={2}
                    value={notes}
                    onChange={(event) => setNotes(event.target.value)}
                    placeholder="Record why this decision was made"
                  />
                </Field>
                <Field label="Target repository (optional)" htmlFor="verify-target-repo" hint="Leave blank to use the backend-configured repository.">
                  <Input
                    id="verify-target-repo"
                    value={targetRepo}
                    onChange={(event) => setTargetRepo(event.target.value)}
                    placeholder="owner/repo"
                  />
                </Field>
                <p className="leading-relaxed text-ink-muted">
                  Human approval is required before verification or a draft PR. Creating a draft PR does not merge anything; backend errors are shown honestly when prerequisites are missing.
                </p>
              </CardFooter>
            </Card>
          </aside>

          <div className="min-w-0 space-y-4">
            <Card>
              <CardHeader>
                <CardTitle title="Investigation context" subtitle="Report, status, and recorded test runs from /report" />
                {report && <StatusBadge status={report.verification_status} dot />}
              </CardHeader>
              <CardContent className="space-y-4">
                {loadingReport && <LoadingState label="Loading investigation report" rows={4} />}
                {!loadingReport && reportError && (
                  <ErrorState code="REPORT_UNAVAILABLE" message={reportError} onRetry={() => void loadReport(selectedId)} />
                )}
                {!loadingReport && !reportError && report && (
                  <>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="bl-label">Verification status</span>
                      <StatusBadge status={report.verification_status} dot />
                      <span className="bl-label ml-2">Test outcome</span>
                      <StatusBadge status={report.test_outcome} />
                      <span className="bl-label ml-2">Review decision</span>
                      <StatusBadge status={report.review_decision} />
                      <span className="ml-auto font-mono text-[11px] text-ink-muted">Policy {report.policy_version}</span>
                    </div>
                    <div className="border border-border-subtle bg-bg-elevated/30 p-3">
                      <p className="bl-label">Original bug report</p>
                      <h3 className="mt-1 font-headline text-sm font-bold text-ink">{report.bug.title}</h3>
                      <p className="mt-1 whitespace-pre-line text-xs text-ink-secondary">{report.bug.description || 'No description recorded.'}</p>
                    </div>
                    <div className="grid gap-3 md:grid-cols-2">
                      <div>
                        <p className="bl-label mb-1.5">Hypotheses</p>
                        {report.hypotheses.length ? (
                          <ul className="space-y-1 text-xs text-ink-secondary">
                            {report.hypotheses.map((hypothesis, index) => (
                              <li key={index}><StatusBadge status={hypothesis.status} className="mr-1.5" />{hypothesis.statement}</li>
                            ))}
                          </ul>
                        ) : <p className="text-xs text-ink-muted">No hypotheses recorded.</p>}
                      </div>
                      <div>
                        <p className="bl-label mb-1.5">Limitations</p>
                        {report.limitations.length ? (
                          <ul className="list-disc space-y-1 pl-4 text-xs text-ink-secondary">
                            {report.limitations.map((limitation, index) => <li key={index}>{limitation}</li>)}
                          </ul>
                        ) : <p className="text-xs text-ink-muted">No limitations recorded.</p>}
                      </div>
                    </div>
                    <div>
                      <p className="bl-label mb-1.5">Test results in report</p>
                      {report.test_runs.length ? (
                        <DataTable caption="Test runs recorded in the investigation report" rows={report.test_runs} rowKey={(run) => `${run.command}-${run.started_at ?? run.outcome}`} columns={reportTestColumns} />
                      ) : <p className="text-xs text-ink-muted">No test runs recorded in the report yet.</p>}
                    </div>
                  </>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Impact analysis" subtitle="Indexed code graph edges and affected tests" />
                {impact && <Badge tone="neutral">graph {impact.graph_version.slice(0, 8)}</Badge>}
              </CardHeader>
              <CardContent className="space-y-3">
                {loadingImpact && <LoadingState label="Loading impact analysis" rows={3} />}
                {!loadingImpact && impactError && (
                  <ErrorState code="IMPACT_UNAVAILABLE" message={impactError} onRetry={() => void loadImpact(selectedId)} />
                )}
                {!loadingImpact && !impactError && impact && (
                  <>
                    <div className="flex flex-wrap gap-2">
                      <Chip label="repo" value={impact.repo} />
                      <Chip label="direct edges" value={impact.direct.length} />
                      <Chip label="transitive edges" value={impact.transitive.length} />
                      <Chip label="affected tests" value={impact.affected_tests.length} />
                    </div>
                    {impact.disclaimer && (
                      <p className="border-l-4 border-accent-yellow bg-accent-yellow-soft px-3 py-2 text-xs text-ink-secondary">{impact.disclaimer}</p>
                    )}
                    <div>
                      <p className="bl-label mb-1">Direct edges (up to 12)</p>
                      {impact.direct.length ? (
                        <ul className="space-y-1 font-mono text-[11px] text-ink-secondary">
                          {impact.direct.slice(0, 12).map((edge, index) => (
                            <li key={index} className="break-all">{edge.src} → {edge.dst} ({edge.edge_type})</li>
                          ))}
                        </ul>
                      ) : <p className="text-xs text-ink-muted">No direct edges observed.</p>}
                      {impact.direct.length > 12 && <p className="mt-1 text-xs text-ink-muted">…and {impact.direct.length - 12} more direct edges</p>}
                    </div>
                    {impact.affected_tests.length > 0 && (
                      <div>
                        <p className="bl-label mb-1">Affected tests</p>
                        <ul className="list-disc space-y-0.5 pl-4 font-mono text-[11px] text-ink-secondary">
                          {impact.affected_tests.map((test, index) => <li key={index} className="break-all">{test}</li>)}
                        </ul>
                      </div>
                    )}
                  </>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Patch proposal & code context" subtitle="Candidate diff generated by the backend; nothing is applied automatically." />
                {proposal && <Badge tone="info">{proposal.agent_runtime}</Badge>}
              </CardHeader>
              <CardContent>
                <Tabs defaultValue="diff">
                  <TabsList>
                    <TabsTrigger value="diff">Proposed diff</TabsTrigger>
                    <TabsTrigger value="original">Original code context</TabsTrigger>
                  </TabsList>
                  <TabsContent value="diff">
                    {proposal ? (
                      <div className="space-y-3">
                        <div className="flex flex-wrap gap-2">
                          <Chip label="changed files" value={changedFiles.length || '—'} />
                          <Chip label="ran tests" value={String(proposal.ran_tests)} />
                        </div>
                        {changedFiles.length > 0 && (
                          <div>
                            <p className="bl-label mb-1">Changed files</p>
                            <ul className="flex flex-wrap gap-1.5">
                              {changedFiles.map((file, index) => <li key={`${file}-${index}`}><Badge tone="neutral">{file}</Badge></li>)}
                            </ul>
                          </div>
                        )}
                        <UnifiedDiff diff={proposal.diff} />
                      </div>
                    ) : (
                      <EmptyState title="No patch proposal yet" body="Generate a patch proposal to inspect the candidate unified diff." />
                    )}
                  </TabsContent>
                  <TabsContent value="original">
                    {report ? (
                      <div className="space-y-3">
                        <div className="border border-border-subtle bg-bg-elevated/30 p-3">
                          <p className="bl-label">Original bug</p>
                          <p className="mt-1 text-xs font-semibold text-ink">{report.bug.title}</p>
                          <p className="mt-1 whitespace-pre-line text-xs text-ink-secondary">{report.bug.description || 'No description recorded.'}</p>
                        </div>
                        <div>
                          <p className="bl-label mb-1.5">Code locations from report</p>
                          {report.code_locations.length ? (
                            <DataTable caption="Code locations recorded in the investigation report" rows={report.code_locations} rowKey={(loc) => `${loc.file_path}-${loc.start_line ?? 0}-${loc.symbol ?? ''}`} columns={locationColumns} />
                          ) : <p className="text-xs text-ink-muted">No code locations were recorded in this report.</p>}
                        </div>
                      </div>
                    ) : loadingReport
                      ? <LoadingState label="Loading code context from report" rows={3} />
                      : <p className="text-xs text-ink-muted">Original code context is shown when the investigation report is available.</p>}
                  </TabsContent>
                </Tabs>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle title="Verification execution" subtitle="Actual test execution evidence from /verify" />
                {verification && <Badge tone={verification.verdict === 'VERIFIED' ? 'success' : verification.verdict === 'FAILED' ? 'danger' : 'warning'}>{verification.verdict}</Badge>}
              </CardHeader>
              <CardContent className="space-y-3">
                <Field
                  label="Optional test command override"
                  htmlFor="verify-command"
                  hint="Backend enforces its allowlist and approval gate. Leave blank for detection from the candidate diff."
                >
                  <Input
                    id="verify-command"
                    value={command}
                    onChange={(event) => setCommand(event.target.value)}
                    placeholder="Leave blank for backend detection from the candidate diff"
                    className="font-mono text-xs"
                  />
                </Field>

                {verification ? (
                  <div className="space-y-3">
                    <div className="flex flex-wrap gap-2">
                      <Chip label="policy" value={verification.policy_version} />
                      <Chip label="verdict" value={verification.verdict} />
                    </div>
                    {verification.reasons.length > 0 && (
                      <ul className="list-disc space-y-1 border-l-4 border-accent-yellow bg-accent-yellow-soft px-4 py-2 text-xs text-ink-secondary">
                        {verification.reasons.map((reason, index) => <li key={index}>{reason}</li>)}
                      </ul>
                    )}
                    <div className="grid gap-3 md:grid-cols-2">
                      <RunBlock title="Baseline run" run={verification.baseline_run} />
                      <RunBlock title="Candidate run" run={verification.candidate_run} />
                    </div>
                    <div>
                      <p className="bl-label mb-1.5">Integrity checks (fields returned by /verify)</p>
                      {verification.integrity && Object.keys(verification.integrity).length > 0 ? (
                        <dl className="grid gap-2 sm:grid-cols-2">
                          {Object.entries(verification.integrity).map(([key, value]) => (
                            <div key={key} className="border border-border-subtle bg-bg-elevated/30 p-2">
                              <dt className="bl-label">{key.replace(/_/g, ' ')}</dt>
                              <dd className="mt-1 break-all font-mono text-[11px] text-ink-secondary">
                                {typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean'
                                  ? String(value)
                                  : JSON.stringify(value)}
                              </dd>
                            </div>
                          ))}
                        </dl>
                      ) : (
                        <p className="text-xs text-ink-muted">No integrity details returned by /verify.</p>
                      )}
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-ink-muted">No verification run yet. Generate a proposal, record human approval if required, then verify.</p>
                )}
              </CardContent>
            </Card>

            <div className="grid gap-4 md:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle title="Human review decision" />
                  {review && <StatusBadge status={review.decision} />}
                </CardHeader>
                <CardContent>
                  {review ? (
                    <div className="space-y-1 text-xs text-ink-secondary">
                      <p>Reviewer: <span className="font-mono font-bold text-ink">{review.reviewer}</span></p>
                      <p>Notes: {review.notes || '—'}</p>
                      <p className="font-mono text-[11px] text-ink-muted">{review.decided_at}</p>
                    </div>
                  ) : <p className="text-xs text-ink-muted">No review decision recorded. Human review is mandatory before merging.</p>}
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle title="Draft PR status" />
                  {draftPR && <Badge tone={draftPR.merged ? 'danger' : 'info'}>{draftPR.merged ? 'MERGED (per backend)' : 'DRAFT'}</Badge>}
                </CardHeader>
                <CardContent>
                  {draftPR ? (
                    <div className="space-y-1 text-xs">
                      <p className="break-all font-mono text-ink">{draftPR.pr_url}</p>
                      <p className="text-ink-secondary">{draftPR.body}</p>
                      <p className="font-medium text-ink-muted">A draft PR does not merge changes; a human must review and merge it.</p>
                    </div>
                  ) : <p className="text-xs text-ink-muted">No draft PR requested. Backend requires GitHub/branch prerequisites and reports honestly if unavailable.</p>}
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingAction)}
        onOpenChange={(open) => { if (!open) setPendingAction(null); }}
        title={pendingAction ? CONFIRM_COPY[pendingAction].title : 'Confirm action'}
        description={pendingAction ? CONFIRM_COPY[pendingAction].description : ''}
        confirmLabel={pendingAction ? CONFIRM_COPY[pendingAction].label : 'Confirm'}
        variant={pendingAction ? CONFIRM_COPY[pendingAction].variant : 'primary'}
        loading={busyActions.length > 0}
        onConfirm={() => void confirmAction()}
      />
    </div>
  );
}

function ActionButton({ label, onClick, busy, primary = false }: {
  label: string;
  onClick: () => void;
  busy: boolean;
  primary?: boolean;
}) {
  return (
    <Button
      type="button"
      variant={primary ? 'primary' : 'secondary'}
      loading={busy}
      onClick={onClick}
      className="w-full justify-start"
    >
      {label}
    </Button>
  );
}

function Chip({ label, value }: { label: string; value: string | number }) {
  return (
    <span className="border border-border-subtle bg-bg-elevated/40 px-2 py-0.5 font-mono text-[11px]">
      <span className="text-ink-muted">{label}: </span>
      <span className="font-bold text-ink">{value}</span>
    </span>
  );
}

function RunBlock({ title, run }: { title: string; run: TestRunRecord | null }) {
  return (
    <div className="border border-border-subtle bg-bg-elevated/30 p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="bl-label">{title}</span>
        {run && <StatusBadge status={run.outcome} />}
      </div>
      {run ? (
        <>
          <div className="mt-2 flex flex-wrap gap-2 font-mono text-[10px] text-ink-muted">
            <span>exit={String(run.exit_code)}</span>
            <span>duration={formatDuration(run.duration_ms)}</span>
            {run.command && <span className="break-all">command={run.command}</span>}
          </div>
          <pre className="mt-2 max-h-40 overflow-auto border border-border-subtle bg-white p-2 font-mono text-[10px] whitespace-pre-wrap text-ink-secondary">
            {[run.stdout, run.stderr].filter(Boolean).join('\nSTDERR:\n') || 'No output captured.'}
          </pre>
        </>
      ) : (
        <p className="mt-2 text-xs text-ink-muted">No test run recorded.</p>
      )}
    </div>
  );
}

function UnifiedDiff({ diff }: { diff: string }) {
  const lines = parseUnifiedDiff(diff);
  if (!diff.trim()) return <p className="text-xs text-ink-muted">No diff returned by the proposal endpoint.</p>;
  const rowStyles: Record<DiffLine['kind'], string> = {
    add: 'bg-accent-green-soft text-[#0b5b43]',
    remove: 'bg-accent-red-soft text-[#8f241c]',
    context: 'bg-white text-ink-secondary',
    header: 'bg-bg-elevated font-bold text-ink',
    meta: 'bg-bg-elevated/60 text-ink-muted',
  };
  const marker: Record<DiffLine['kind'], string> = { add: '+', remove: '-', context: ' ', header: '@', meta: '' };
  return (
    <div role="region" aria-label="Unified diff" className="max-h-[420px] overflow-auto border border-border-subtle bl-scroll">
      <table className="w-full border-collapse font-mono text-[11px] leading-5">
        <tbody>
          {lines.map((line, index) => (
            <tr key={index} className={rowStyles[line.kind]}>
              <td className="w-10 select-none border-r border-border-muted px-1.5 text-right text-[10px] text-ink-muted tabular-nums">
                {line.oldLine ?? ''}
              </td>
              <td className="w-10 select-none border-r border-border-muted px-1.5 text-right text-[10px] text-ink-muted tabular-nums">
                {line.newLine ?? ''}
              </td>
              <td className="w-4 select-none text-center font-bold">{marker[line.kind]}</td>
              <td className="whitespace-pre px-2">{line.text || ' '}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
