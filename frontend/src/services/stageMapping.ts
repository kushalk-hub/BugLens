import type { InvestigationStatus, InvestigationStep, StepStatus } from '@/types';

export type StageId =
  | 'submit'
  | 'retrieve'
  | 'localize'
  | 'graph'
  | 'plan'
  | 'tests'
  | 'report';

export type GraphifyState = 'pending' | 'ready' | 'failed';

export interface StageContext {
  submitted: boolean;
  investigationStatus: InvestigationStatus;
  reportReady: boolean;
  hypothesesCount: number;
  testRunsCount: number;
  testRunnerError: string | null;
  graphifyState: GraphifyState;
  graphifyError?: string | null;
}

export interface StageState {
  id: StageId;
  label: string;
  status: StepStatus;
  detail: string | null;
  sourceStep?: InvestigationStep | null;
}

export interface StageMappingResult {
  stages: StageState[];
  extras: InvestigationStep[];
}

const STAGE_LABELS: Record<StageId, string> = {
  submit: 'Submit Bug',
  retrieve: 'Retrieve History',
  localize: 'Localize Code',
  plan: 'Plan Hypotheses',
  graph: 'Code Graph',
  tests: 'Run Tests',
  report: 'Evidence Report',
};

const RETRIEVE_RE = /histor|similar reports/i;
const LOCALIZE_RE = /code location|associated|execution path/i;

function isTerminal(status: InvestigationStatus): boolean {
  return status === 'COMPLETED' || status === 'FAILED' || status === 'BLOCKED' || status === 'NEEDS_REVIEW';
}

function firstMatch(
  steps: InvestigationStep[],
  consumed: Set<number>,
  re: RegExp
): { step: InvestigationStep; index: number } | null {
  for (let i = 0; i < steps.length; i++) {
    if (consumed.has(i)) continue;
    if (re.test(steps[i].name)) return { step: steps[i], index: i };
  }
  return null;
}

/**
 * Build a stage from the backend's keyed step. The step's own `summary` is what the
 * stage produced; a step that failed and recorded `error` says so; only when neither
 * exists does the stage fall back to the context-derived value.
 */
function stageFromStep(
  id: StageId,
  step: InvestigationStep,
  fallbackDetail: string | null,
): StageState {
  return {
    id,
    label: step.name || STAGE_LABELS[id],
    status: step.status,
    detail: step.summary ?? step.error ?? fallbackDetail,
    sourceStep: step,
  };
}

export function mapStepsToStages(
  steps: InvestigationStep[],
  ctx: StageContext
): StageMappingResult {
  const consumed = new Set<number>();
  const keyed = new Map<StageId, { step: InvestigationStep; index: number }>();
  steps.forEach((step, index) => {
    if (!step.key) return;
    keyed.set(step.key as StageId, { step, index });
    consumed.add(index);
  });

  // Keyed steps win. Keyless steps (records written before the backend started
  // carrying keys) keep the name-based mapping below, so old investigations stay
  // renderable instead of showing seven empty stages.
  const retrieveHit = keyed.get('retrieve') ?? firstMatch(steps, consumed, RETRIEVE_RE);
  if (retrieveHit) consumed.add(retrieveHit.index);
  const localizeHit = keyed.get('localize') ?? firstMatch(steps, consumed, LOCALIZE_RE);
  if (localizeHit) consumed.add(localizeHit.index);

  const extras = steps.filter((_, i) => !consumed.has(i));
  const terminal = isTerminal(ctx.investigationStatus);

  const submit: StageState = keyed.has('submit')
    ? stageFromStep('submit', keyed.get('submit')!.step, ctx.submitted ? null : 'Not submitted.')
    : {
        id: 'submit',
        label: STAGE_LABELS.submit,
        status: ctx.submitted ? 'DONE' : 'PENDING',
        detail: ctx.submitted ? null : 'Not submitted.',
      };

  const retrieve: StageState = keyed.has('retrieve')
    ? stageFromStep('retrieve', keyed.get('retrieve')!.step, 'No retrieval step reported.')
    : retrieveHit
      ? { id: 'retrieve', label: STAGE_LABELS.retrieve, status: retrieveHit.step.status, detail: null, sourceStep: retrieveHit.step }
      : { id: 'retrieve', label: STAGE_LABELS.retrieve, status: 'PENDING', detail: 'No retrieval step reported.' };

  const localize: StageState = keyed.has('localize')
    ? stageFromStep('localize', keyed.get('localize')!.step, 'No localization step reported.')
    : localizeHit
      ? { id: 'localize', label: STAGE_LABELS.localize, status: localizeHit.step.status, detail: null, sourceStep: localizeHit.step }
      : { id: 'localize', label: STAGE_LABELS.localize, status: 'PENDING', detail: 'No localization step reported.' };

  let graphStatus: StepStatus = 'PENDING';
  let graphDetail: string | null = 'Graph generation pending.';
  if (ctx.graphifyState === 'ready') {
    graphStatus = 'DONE';
    graphDetail = null;
  } else if (ctx.graphifyState === 'failed') {
    graphStatus = 'FAILED';
    graphDetail = ctx.graphifyError ?? 'Graph generation failed.';
  }
  const graph: StageState = keyed.has('graph')
    ? stageFromStep('graph', keyed.get('graph')!.step, graphDetail)
    : { id: 'graph', label: STAGE_LABELS.graph, status: graphStatus, detail: graphDetail };

  const planDone = ctx.reportReady && terminal;
  const plan: StageState = keyed.has('plan')
    ? stageFromStep('plan', keyed.get('plan')!.step, planDone ? null : 'Hypotheses pending.')
    : {
        id: 'plan',
        label: STAGE_LABELS.plan,
        status: planDone ? 'DONE' : 'PENDING',
        detail: planDone ? null : 'Hypotheses pending.',
      };

  let testsStatus: StepStatus = 'PENDING';
  let testsDetail: string | null = 'Not run.';
  if (ctx.testRunnerError) {
    testsStatus = 'FAILED';
    testsDetail = ctx.testRunnerError;
  } else if (ctx.testRunsCount > 0) {
    testsStatus = 'DONE';
    testsDetail = null;
  }
  const tests: StageState = keyed.has('tests')
    ? stageFromStep('tests', keyed.get('tests')!.step, testsDetail)
    : { id: 'tests', label: STAGE_LABELS.tests, status: testsStatus, detail: testsDetail };

  const report: StageState = keyed.has('report')
    ? stageFromStep(
        'report',
        keyed.get('report')!.step,
        ctx.reportReady ? null : 'Report locked until ready.',
      )
    : {
        id: 'report',
        label: STAGE_LABELS.report,
        status: ctx.reportReady ? 'DONE' : 'PENDING',
        detail: ctx.reportReady ? null : 'Report locked until ready.',
      };

  return { stages: [submit, retrieve, localize, plan, graph, tests, report], extras };
}
