import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StepList } from '../components/StepList';
import type { InvestigationStep } from '../types';

const makeStep = (overrides: Partial<InvestigationStep> = {}): InvestigationStep => ({
  name: 'Test step',
  status: 'PENDING',
  started_at: null,
  finished_at: null,
  error: null,
  ...overrides,
});

describe('StepList', () => {
  it('shows empty state when no steps', () => {
    render(<StepList steps={[]} />);
    expect(screen.getByText(/No investigation steps yet/i)).toBeTruthy();
  });

  it('renders step name', () => {
    render(<StepList steps={[makeStep({ name: 'Reproduce the bug' })]} />);
    expect(screen.getByText('Reproduce the bug')).toBeTruthy();
  });

  it('renders error text when present', () => {
    render(<StepList steps={[makeStep({ status: 'FAILED', error: 'Timeout exceeded' })]} />);
    expect(screen.getByText('Timeout exceeded')).toBeTruthy();
  });

  it('renders multiple steps', () => {
    const steps = [
      makeStep({ name: 'Step 1', status: 'DONE' }),
      makeStep({ name: 'Step 2', status: 'RUNNING' }),
      makeStep({ name: 'Step 3', status: 'PENDING' }),
    ];
    render(<StepList steps={steps} />);
    expect(screen.getByText('Step 1')).toBeTruthy();
    expect(screen.getByText('Step 2')).toBeTruthy();
    expect(screen.getByText('Step 3')).toBeTruthy();
  });
});
