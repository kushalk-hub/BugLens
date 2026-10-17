import { describe, it, expect } from 'vitest';
import { fitScale } from '@/components/canvas/FlowCanvas';

describe('fitScale', () => {
  it('scales down so the full artboard fits a narrow container', () => {
    const scale = fitScale(1720, 1100);
    expect(scale).toBeLessThan(1);
    expect(scale).toBeGreaterThan(0.35);
  });

  it('never upscales beyond 1 on wide containers', () => {
    expect(fitScale(1720, 1900)).toBe(1);
  });

  it('clamps at the minimum instead of becoming unreadable', () => {
    expect(fitScale(1720, 300)).toBe(0.35);
  });

  it('floors to two decimals', () => {
    expect(String(fitScale(1720, 1233)).length).toBeLessThanOrEqual(5);
  });
});
