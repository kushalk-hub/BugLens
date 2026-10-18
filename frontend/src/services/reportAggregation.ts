import type { LLMCallTelemetry } from '@/types';

/**
 * Deterministic reporting helpers shared by the report page and the
 * investigation process view. Every value shown in the UI must come from
 * these functions or API data — nothing here invents measurements.
 */

export type TestOutcomeLabel = 'PASSED' | 'FAILED' | 'INCONCLUSIVE' | 'NOT RUN' | 'NO TEST RUNS';

/** Backend enum values for TestOutcome (shared/api_contracts). */
export type RawTestOutcome = 'PASSED' | 'FAILED' | 'INCONCLUSIVE' | 'NOT_RUN' | 'NOT RUN';

/**
 * Deterministic aggregation rule (spec D2):
 * zero runs -> NO TEST RUNS; any FAILED -> FAILED; else any INCONCLUSIVE ->
 * INCONCLUSIVE; else any NOT_RUN -> NOT RUN; else PASSED.
 */
export function aggregateTestOutcome(outcomes: ReadonlyArray<string | null | undefined>): TestOutcomeLabel {
  if (outcomes.length === 0) return 'NO TEST RUNS';
  const normalized = outcomes.filter((o): o is string => Boolean(o));
  if (normalized.some((o) => o === 'FAILED')) return 'FAILED';
  if (normalized.some((o) => o === 'INCONCLUSIVE')) return 'INCONCLUSIVE';
  if (normalized.some((o) => o === 'NOT_RUN' || o === 'NOT RUN')) return 'NOT RUN';
  return 'PASSED';
}

export interface DurationLabel {
  value: string;
  kind: 'elapsed' | 'duration' | 'unknown';
}

function secondsBetween(from: Date, to: Date): number {
  return Math.max(0, Math.round((to.getTime() - from.getTime()) / 1000));
}

function parse(value: string | null | undefined): Date | null {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * RUNNING -> now - startedAt ("Ns elapsed"); terminal -> finished - started
 * ("Ns"); any required timestamp missing -> unknown ("—"). The caller maps
 * investigation-level telemetry onto startedAt/finishedAt (created_at /
 * updated_at); step-level timestamps are only ever used via buildStepTimeline.
 */
export function durationLabel(
  status: string | undefined,
  startedAt: string | null | undefined,
  finishedAt: string | null | undefined,
  now: () => Date = () => new Date(),
): DurationLabel {
  const start = parse(startedAt);
  if (!start) return { value: '—', kind: 'unknown' };
  const terminal = status !== undefined && status !== 'RUNNING' && status !== 'PENDING';
  if (terminal) {
    const end = parse(finishedAt);
    if (!end) return { value: '—', kind: 'unknown' };
    return { value: `${secondsBetween(start, end)}s`, kind: 'duration' };
  }
  return { value: `${secondsBetween(start, now())}s elapsed`, kind: 'elapsed' };
}

export type TimelineKind = 'started' | 'finished' | 'error';

export interface TimelineEvent {
  at: string;
  label: string;
  kind: TimelineKind;
}

export interface TimelineStepInput {
  name: string;
  status?: string;
  started_at?: string | null;
  finished_at?: string | null;
  error?: string | null;
}

/**
 * Deterministic event list derived only from step timestamps (spec D4):
 * per step a `started` event and — unless the step errored — a `finished`
 * event; the error supersedes. Sort key is (timestamp, input step order);
 * events with no timestamp are omitted, never invented.
 */
export function buildStepTimeline(steps: ReadonlyArray<TimelineStepInput>): TimelineEvent[] {
  const events: Array<TimelineEvent & { order: number }> = [];
  steps.forEach((step, order) => {
    const start = parse(step.started_at);
    if (start) events.push({ at: step.started_at!, label: `${step.name} started`, kind: 'started', order });
    const end = parse(step.finished_at);
    if (end) {
      if (step.error) {
        events.push({ at: step.finished_at!, label: `${step.name} error: ${step.error}`, kind: 'error', order });
      } else {
        events.push({ at: step.finished_at!, label: `${step.name} finished`, kind: 'finished', order });
      }
    }
  });
  return events
    .sort((a, b) => {
      const timeDiff = a.at.localeCompare(b.at);
      return timeDiff !== 0 ? timeDiff : a.order - b.order;
    })
    .map(({ at, label, kind }) => ({ at, label, kind }));
}

/**
 * Where the report's hypotheses came from.
 *
 * A report's hypotheses are either model output or the deterministic template, and
 * the two are not interchangeable: presenting template text as analysis is the one
 * thing this system must never do. The hypotheses card is prefixed with this
 * label, and when no model call was recorded the reason is stated rather than
 * left for the reader to guess.
 */

export type ReasoningTone = 'llm' | 'heuristic';

export interface ReasoningSource {
  tone: ReasoningTone;
  /** Short provenance label for the hypotheses card header. */
  label: string;
  /** Longer one-line explanation, including the reason a model plan was not used. */
  detail: string;
}

const LABEL_LLM = 'REASONED BY';
const LABEL_HEURISTIC = 'DETERMINISTIC TEMPLATE — NO LLM PLAN';

function formatLatency(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${Math.round(ms)}ms`;
}

export function describeReasoningSource(llmCalls: ReadonlyArray<LLMCallTelemetry>): ReasoningSource {
  const calls = llmCalls ?? [];
  const last = calls[calls.length - 1];

  if (last === undefined) {
    return {
      tone: 'heuristic',
      label: LABEL_HEURISTIC,
      detail: 'No LLM call was recorded for this investigation, so the hypotheses are the deterministic template.',
    };
  }

  if (last.succeeded) {
    return {
      tone: 'llm',
      label: `${LABEL_LLM} ${last.model}`,
      detail: `${last.provider}/${last.model} · ${formatLatency(last.latency_ms)} · ${
        last.prompt_tokens ?? 0
      }/${last.completion_tokens ?? 0} tokens`,
    };
  }

  // A discarded model call still has something to say: *why* it was discarded.
  // Rate limits and upstream failures are different problems, so name which.
  const code = (last.error || '').split(':')[0].trim();
  const cause =
    code === 'RATE_LIMITED'
      ? 'the provider rate limit was hit'
      : code === 'UPSTREAM_ERROR'
        ? 'the provider failed'
        : 'the model returned unusable output';

  return {
    tone: 'heuristic',
    label: LABEL_HEURISTIC,
    detail: `${cause}${
      last.error ? `: ${last.error}` : ''
    }. The hypotheses below are the deterministic template, not model output.`,
  };
}
