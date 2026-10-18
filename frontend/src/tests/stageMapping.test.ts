import { describe, it, expect } from 'vitest';
import { mapStepsToStages } from '@/services/stageMapping';
import type { InvestigationStep } from '@/types';

function step(name: string, status: InvestigationStep['status'] = 'PENDING'): InvestigationStep {
  return { name, status, started_at: null, finished_at: null, error: null };
}

/** A step as the backend sends it: key, name, status, and what it produced. */
function keyedStep(
  fields: Partial<InvestigationStep> & Pick<InvestigationStep, 'name' | 'status'>,
): InvestigationStep {
  return { started_at: null, finished_at: null, error: null, ...fields };
}

const CTX = {
  submitted: true,
  investigationStatus: 'RUNNING' as const,
  reportReady: false,
  hypothesesCount: 0,
  testRunsCount: 0,
  testRunnerError: null,
  graphifyState: 'pending' as const,
};

describe('mapStepsToStages', () => {
  it('maps all heuristic planner phrasing variants without index fallback', () => {
    const steps = [
      step('Clarify and reproduce the reported behavior', 'DONE'),
      step('Trace the execution path related to the reported behavior', 'RUNNING'),
      step('Locate code associated with the reported behavior'),
      step('Search available history for similar reports', 'DONE'),
      step('Run relevant tests after identifying a candidate explanation'),
    ];
    const { stages, extras } = mapStepsToStages(steps, CTX);
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.submit.status).toBe('DONE');
    expect(byId.retrieve.status).toBe('DONE');
    expect(byId.localize.status).toBe('RUNNING');
    expect(byId.plan.status).toBe('PENDING');
    expect(byId.tests.status).toBe('PENDING');
    expect(byId.report.status).toBe('PENDING');
    expect(extras.some((e) => /reproduce/i.test(e.name))).toBe(true);
  });

  it('maps conditional variants (stack trace / supplied locations / supplied history)', () => {
    const steps = [
      step('Trace the supplied stack trace to identify the failing execution path', 'DONE'),
      step('Inspect supplied candidate code locations against the reported behavior', 'DONE'),
      step('Compare supplied historical matches with the current report', 'DONE'),
    ];
    const { stages, extras } = mapStepsToStages(steps, CTX);
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    // Trace step matches the execution-path rule and is consumed by localize;
    // the second localize-flavored step honestly overflows to extras.
    expect(byId.localize.status).toBe('DONE');
    expect(byId.localize.sourceStep?.name).toMatch(/stack trace/i);
    expect(byId.retrieve.status).toBe('DONE');
    expect(extras.map((e) => e.name)).toContain(
      'Inspect supplied candidate code locations against the reported behavior'
    );
  });

  it('leaves unknown steps visible instead of force-mapping', () => {
    const { stages, extras } = mapStepsToStages([step('Custom LLM rerank pass')], CTX);
    expect(extras.map((e) => e.name)).toContain('Custom LLM rerank pass');
    expect(stages.find((s) => s.id === 'retrieve')?.status).toBe('PENDING');
  });

  it('marks plan/tests/report/graph DONE only on real evidence', () => {
    const { stages } = mapStepsToStages([], {
      ...CTX,
      investigationStatus: 'COMPLETED',
      reportReady: true,
      testRunsCount: 2,
      graphifyState: 'ready',
    });
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.plan.status).toBe('DONE');
    expect(byId.tests.status).toBe('DONE');
    expect(byId.graph.status).toBe('DONE');
    expect(byId.report.status).toBe('DONE');
  });

  it('marks tests FAILED only on runner error, graph FAILED on limitation', () => {
    const { stages } = mapStepsToStages([], {
      ...CTX,
      investigationStatus: 'COMPLETED',
      reportReady: true,
      testRunnerError: 'timeout',
      graphifyState: 'failed',
      graphifyError: 'graphify: generation timed out',
    });
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.tests.status).toBe('FAILED');
    expect(byId.graph.status).toBe('FAILED');
  });

  it('binds stages by step key and shows what each stage produced', () => {
    const steps: InvestigationStep[] = [
      keyedStep({ key: 'submit', name: 'Submit Bug', status: 'DONE', summary: 'Created via POST /investigations (201).' }),
      keyedStep({ key: 'retrieve', name: 'Retrieve History', status: 'DONE', summary: '3 historical matches · top score 1.00' }),
      keyedStep({ key: 'plan', name: 'Plan Hypotheses', status: 'DONE', summary: 'source=llm · nvidia/nemotron-3:free · 2.4s' }),
      keyedStep({ key: 'graph', name: 'Code Graph', status: 'DONE', summary: '21 files · 118 symbols · 184 edges · Graphify-Labs' }),
      keyedStep({ key: 'tests', name: 'Run Tests', status: 'DONE', summary: 'pytest tests/test_blueprints.py -q · PASSED' }),
      keyedStep({ key: 'report', name: 'Evidence Report', status: 'DONE', summary: '4 facts · 2 hypotheses · 1 unknown' }),
    ];
    const { stages, extras } = mapStepsToStages(steps, {
      ...CTX,
      reportReady: true,
      testRunsCount: 1,
      graphifyState: 'ready',
    });

    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.submit.detail).toBe('Created via POST /investigations (201).');
    expect(byId.retrieve.detail).toBe('3 historical matches · top score 1.00');
    expect(byId.plan.detail).toBe('source=llm · nvidia/nemotron-3:free · 2.4s');
    expect(byId.graph.detail).toBe('21 files · 118 symbols · 184 edges · Graphify-Labs');
    expect(byId.tests.detail).toBe('pytest tests/test_blueprints.py -q · PASSED');
    expect(byId.report.detail).toBe('4 facts · 2 hypotheses · 1 unknown');

    expect(byId.retrieve.status).toBe('DONE');
    expect(byId.report.status).toBe('DONE');
    expect(extras).toEqual([]);
  });

  it('prefers a keyed step over the context fallback for graph', () => {
    const { stages } = mapStepsToStages(
      [keyedStep({ key: 'graph', name: 'Code Graph', status: 'SKIPPED', error: 'Graph unavailable' })],
      { ...CTX, graphifyState: 'failed', graphifyError: 'graphify: exploded' },
    );
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.graph.status).toBe('SKIPPED');
    expect(byId.graph.detail).toBe('Graph unavailable');
  });

  it('leaves keyless steps in extras when a key is present on another step', () => {
    const { stages, extras } = mapStepsToStages(
      [
        keyedStep({ key: 'retrieve', name: 'Retrieve History', status: 'DONE', summary: '1 historical match' }),
        step('Extra planner detail the model invented'),
      ],
      CTX,
    );
    expect(extras.map((e) => e.name)).toEqual(['Extra planner detail the model invented']);
    const byId = Object.fromEntries(stages.map((s) => [s.id, s]));
    expect(byId.retrieve.detail).toBe('1 historical match');
  });
});
