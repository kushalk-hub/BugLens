import { describe, it, expect } from 'vitest';
import {
  aggregateTestOutcome,
  durationLabel,
  buildStepTimeline,
} from '@/services/reportAggregation';

describe('aggregateTestOutcome', () => {
  it('returns NO TEST RUNS for zero runs', () => {
    expect(aggregateTestOutcome([])).toBe('NO TEST RUNS');
  });

  it('any FAILED wins over everything', () => {
    expect(aggregateTestOutcome(['PASSED', 'FAILED', 'INCONCLUSIVE'])).toBe('FAILED');
  });

  it('INCONCLUSIVE wins when no FAILED', () => {
    expect(aggregateTestOutcome(['PASSED', 'INCONCLUSIVE'])).toBe('INCONCLUSIVE');
  });

  it('NOT RUN wins when no FAILED/INCONCLUSIVE', () => {
    expect(aggregateTestOutcome(['PASSED', 'NOT_RUN'])).toBe('NOT RUN');
  });

  it('all PASSED -> PASSED', () => {
    expect(aggregateTestOutcome(['PASSED', 'PASSED'])).toBe('PASSED');
  });
});

describe('durationLabel', () => {
  const now = () => new Date('2026-10-17T12:10:00Z');

  it('RUNNING computes elapsed from startedAt', () => {
    const r = durationLabel('RUNNING', '2026-10-17T12:00:00Z', undefined, now);
    expect(r).toEqual({ value: '600s elapsed', kind: 'elapsed' });
  });

  it('terminal computes duration from finishedAt - startedAt', () => {
    const r = durationLabel('COMPLETED', '2026-10-17T12:00:00Z', '2026-10-17T12:03:30Z', now);
    expect(r).toEqual({ value: '210s', kind: 'duration' });
  });

  it('missing startedAt -> unknown', () => {
    expect(durationLabel('RUNNING', null, undefined, now)).toEqual({
      value: '—',
      kind: 'unknown',
    });
  });

  it('terminal with missing finishedAt -> unknown (never invents now)', () => {
    expect(durationLabel('COMPLETED', '2026-10-17T12:00:00Z', null, now)).toEqual({
      value: '—',
      kind: 'unknown',
    });
  });
});

describe('buildStepTimeline', () => {
  it('emits started + finished events per step, sorted by time then step order', () => {
    const steps = [
      { name: 'Step A', status: 'DONE', started_at: '2026-10-17T12:00:05Z', finished_at: '2026-10-17T12:00:10Z', error: null },
      { name: 'Step B', status: 'DONE', started_at: '2026-10-17T12:00:00Z', finished_at: '2026-10-17T12:00:04Z', error: null },
    ];
    const events = buildStepTimeline(steps);
    expect(events).toEqual([
      { at: '2026-10-17T12:00:00Z', label: 'Step B started', kind: 'started' },
      { at: '2026-10-17T12:00:04Z', label: 'Step B finished', kind: 'finished' },
      { at: '2026-10-17T12:00:05Z', label: 'Step A started', kind: 'started' },
      { at: '2026-10-17T12:00:10Z', label: 'Step A finished', kind: 'finished' },
    ]);
  });

  it('error supersedes finished for the same step', () => {
    const steps = [
      {
        name: 'Trace',
        status: 'FAILED',
        started_at: '2026-10-17T12:00:00Z',
        finished_at: '2026-10-17T12:00:10Z',
        error: 'runner exploded',
      },
    ];
    const events = buildStepTimeline(steps);
    expect(events).toEqual([
      { at: '2026-10-17T12:00:00Z', label: 'Trace started', kind: 'started' },
      { at: '2026-10-17T12:00:10Z', label: 'Trace error: runner exploded', kind: 'error' },
    ]);
  });

  it('events without a timestamp are omitted', () => {
    const steps = [
      { name: 'Ghost', status: 'DONE', started_at: null, finished_at: '2026-10-17T12:00:00Z', error: null },
    ];
    expect(buildStepTimeline(steps)).toEqual([
      { at: '2026-10-17T12:00:00Z', label: 'Ghost finished', kind: 'finished' },
    ]);
  });

  it('equal timestamps keep the input step order', () => {
    const steps = [
      { name: 'First', status: 'DONE', started_at: '2026-10-17T12:00:00Z', finished_at: null, error: null },
      { name: 'Second', status: 'DONE', started_at: '2026-10-17T12:00:00Z', finished_at: null, error: null },
    ];
    expect(buildStepTimeline(steps).map((e) => e.label)).toEqual([
      'First started',
      'Second started',
    ]);
  });
});
