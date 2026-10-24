/**
 * Deterministic mapping from the backend's lifecycle steps to the five
 * canonical investigation stages shown on the canvas. Every stage state is
 * derived from API data or caller-supplied context — nothing here is invented.
 */

import type { InvestigationStatus, InvestigationStep, StepStatus } from '@/types';

export type StageId = 'submit' | 'graph' | 'plan' | 'tests' | 'report';

export type GraphifyState = 'pending' | 'ready' | 'failed';

export interface StageState {
  id: StageId;
  label: string;
  status: StepStatus;
  detail: string | null;
  /** The backend step this stage was derived from, when one exists. */
  sourceStep: InvestigationStep | null;
}

export interface StageMappingOptions {
  submitted: boolean;
  investigationStatus: InvestigationStatus;
  reportReady: boolean;
  hypothesesCount: number;
  testRunsCount: number;
  testRunnerError: string | null;
  graphifyState: GraphifyState;
  graphifyError: string | null;
}

export interface StageMappingResult {
  stages: StageState[];
}

const LABELS: Record<StageId, string> = {
  submit: 'Submit bug',
  graph: 'Generate code graph',
  plan: 'Plan & hypotheses',
  tests: 'Run tests',
  report: 'Assemble report',
};

function isTerminal(status: InvestigationStatus): boolean {
  return status !== 'RUNNING' && status !== 'PENDING';
}

function isTestStep(step: InvestigationStep): boolean {
  return /test/i.test(step.name);
}

/** Roll several step statuses into a single lifecycle status. */
function aggregate(statuses: StepStatus[], fallback: StepStatus): StepStatus {
  if (statuses.length === 0) return fallback;
  if (statuses.some((s) => s === 'FAILED')) return 'FAILED';
  if (statuses.some((s) => s === 'RUNNING')) return 'RUNNING';
  if (statuses.every((s) => s === 'DONE')) return 'DONE';
  if (statuses.every((s) => s === 'DONE' || s === 'SKIPPED')) return 'DONE';
  return 'PENDING';
}

function firstError(steps: InvestigationStep[]): string | null {
  return steps.find((step) => step.error)?.error ?? null;
}

export function mapStepsToStages(
  steps: ReadonlyArray<InvestigationStep>,
  options: StageMappingOptions
): StageMappingResult {
  const {
    submitted,
    investigationStatus,
    reportReady,
    hypothesesCount,
    testRunsCount,
    testRunnerError,
    graphifyState,
    graphifyError,
  } = options;

  const terminal = isTerminal(investigationStatus);
  const list = [...steps];
  const planSteps = list.filter((step) => !isTestStep(step));
  const testStep = list.find(isTestStep) ?? null;

  const submit: StageState = {
    id: 'submit',
    label: LABELS.submit,
    status: submitted ? 'DONE' : 'PENDING',
    detail: submitted ? 'Investigation accepted by the backend (POST /investigations).' : 'Awaiting submission.',
    sourceStep: null,
  };

  let graphStatus: StepStatus;
  let graphDetail: string | null;
  if (graphifyState === 'ready') {
    graphStatus = 'DONE';
    graphDetail = 'Graphify artifact available.';
  } else if (graphifyState === 'failed') {
    graphStatus = 'FAILED';
    graphDetail = graphifyError ?? 'Graph generation failed.';
  } else if (terminal) {
    graphStatus = 'SKIPPED';
    graphDetail = 'No graph artifact was produced for this investigation.';
  } else {
    graphStatus = investigationStatus === 'PENDING' ? 'PENDING' : 'RUNNING';
    graphDetail = 'Graph generation pending.';
  }

  const graph: StageState = {
    id: 'graph',
    label: LABELS.graph,
    status: graphStatus,
    detail: graphDetail,
    sourceStep: null,
  };

  const planStatus = aggregate(
    planSteps.map((step) => step.status),
    terminal ? 'DONE' : investigationStatus === 'PENDING' ? 'PENDING' : 'RUNNING'
  );
  const plan: StageState = {
    id: 'plan',
    label: LABELS.plan,
    status: planStatus,
    detail: reportReady
      ? `${hypothesesCount} hypotheses in report.`
      : (firstError(planSteps) ?? (planSteps.length ? `${planSteps.length} planning steps recorded.` : null)),
    sourceStep: planSteps[0] ?? null,
  };

  let testsStatus: StepStatus;
  let testsDetail: string | null;
  if (testRunnerError) {
    testsStatus = 'FAILED';
    testsDetail = testRunnerError;
  } else if (testStep) {
    testsStatus = testStep.status;
    testsDetail = testStep.error ?? `${testRunsCount} test runs recorded.`;
  } else if (reportReady) {
    testsStatus = testRunsCount > 0 ? 'DONE' : 'SKIPPED';
    testsDetail = testRunsCount > 0 ? `${testRunsCount} test runs recorded.` : 'No tests were run.';
  } else if (terminal) {
    testsStatus = 'SKIPPED';
    testsDetail = 'No tests were run.';
  } else {
    testsStatus = investigationStatus === 'PENDING' ? 'PENDING' : 'RUNNING';
    testsDetail = 'Tests have not executed yet.';
  }
  const tests: StageState = {
    id: 'tests',
    label: LABELS.tests,
    status: testsStatus,
    detail: testsDetail,
    sourceStep: testStep,
  };

  let reportStatus: StepStatus;
  let reportDetail: string | null;
  if (reportReady) {
    reportStatus = 'DONE';
    reportDetail = 'Report ready.';
  } else if (terminal) {
    reportStatus = investigationStatus === 'FAILED' ? 'FAILED' : 'PENDING';
    reportDetail = investigationStatus === 'FAILED'
      ? 'The run failed before a report could be assembled.'
      : 'Report locked until the run is ready.';
  } else {
    reportStatus = investigationStatus === 'PENDING' ? 'PENDING' : 'RUNNING';
    reportDetail = 'Report locked until the run completes.';
  }
  const report: StageState = {
    id: 'report',
    label: LABELS.report,
    status: reportStatus,
    detail: reportDetail,
    sourceStep: null,
  };

  return { stages: [submit, graph, plan, tests, report] };
}
