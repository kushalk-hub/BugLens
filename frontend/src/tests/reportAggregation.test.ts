import { describe, it, expect } from 'vitest';
import { describeReasoningSource } from '@/services/reportAggregation';
import type { LLMCallTelemetry } from '@/types';

function call(fields: Partial<LLMCallTelemetry> & Pick<LLMCallTelemetry, 'succeeded'>): LLMCallTelemetry {
  return {
    provider: 'openrouter',
    model: 'openrouter/free',
    latency_ms: 0,
    prompt_tokens: null,
    completion_tokens: null,
    error: null,
    ...fields,
  };
}

describe('describeReasoningSource', () => {
  it('labels a successful LLM plan with the model that produced it', () => {
    const r = describeReasoningSource([
      call({ model: 'nvidia/nemotron-3.5-super-vl:free', latency_ms: 23904.9, succeeded: true }),
    ]);
    expect(r.tone).toBe('llm');
    expect(r.label).toBe('REASONED BY nvidia/nemotron-3.5-super-vl:free');
    expect(r.detail).toContain('23.9s');
  });

  it('labels a fallback with the reason, so a template is never shown as reasoning', () => {
    const r = describeReasoningSource([
      call({
        latency_ms: 812.0,
        succeeded: false,
        error: 'TimeoutError: LLM call exceeded 90.0s wall-clock limit',
      }),
    ]);
    expect(r.tone).toBe('heuristic');
    expect(r.label).toBe('DETERMINISTIC TEMPLATE — NO LLM PLAN');
    expect(r.detail).toContain('TimeoutError');
  });

  it('handles the no-telemetry case for records created before provenance existed', () => {
    expect(describeReasoningSource([]).tone).toBe('heuristic');
    expect(describeReasoningSource([]).detail).toMatch(/no llm call/i);
  });

  it('reports a rate limit distinctly from an upstream failure', () => {
    const r = describeReasoningSource([
      call({
        latency_ms: 401.0,
        succeeded: false,
        error: 'RATE_LIMITED: exceeded 20 requests per minute',
      }),
    ]);
    expect(r.tone).toBe('heuristic');
    expect(r.detail).toContain('RATE_LIMITED');
  });
});
