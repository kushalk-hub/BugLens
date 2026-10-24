import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { StepList } from '@/components/StepList';
import type { InvestigationStep } from '@/types';

const steps: InvestigationStep[] = [
  { name: 'Reproduce the reported behavior', status: 'DONE', started_at: '2026-10-15T10:00:00Z', finished_at: '2026-10-15T10:00:05Z', error: null },
  { name: 'Trace the execution path', status: 'RUNNING', started_at: '2026-10-15T10:00:05Z', finished_at: null, error: null },
  { name: 'Locate code', status: 'FAILED', started_at: null, finished_at: null, error: 'graph backend unreachable' },
  { name: 'Search history', status: 'PENDING', started_at: null, finished_at: null, error: null },
];

describe('StepList', () => {
  it('renders each step name', () => {
    render(<StepList steps={steps} />);
    for (const step of steps) {
      expect(screen.getByText(step.name)).toBeInTheDocument();
    }
  });

  it('shows the step error text when present', () => {
    render(<StepList steps={steps} />);
    expect(screen.getByText('graph backend unreachable')).toBeInTheDocument();
  });

  it('expands a step to show timestamps and duration on click', () => {
    render(<StepList steps={steps} />);
    fireEvent.click(screen.getByText('Reproduce the reported behavior'));
    expect(screen.getByText('DONE')).toBeInTheDocument();
    expect(screen.getByText('Duration:')).toBeInTheDocument();
    expect(screen.getAllByText('5.0s').length).toBeGreaterThanOrEqual(1);
  });

  it('shows an honest empty-detail message for steps without data', () => {
    render(<StepList steps={steps} />);
    fireEvent.click(screen.getByText('Search history'));
    expect(screen.getByText('No details available yet.')).toBeInTheDocument();
  });

  it('renders an empty state when there are no steps', () => {
    render(<StepList steps={[]} />);
    expect(screen.getByText('No investigation steps yet.')).toBeInTheDocument();
  });
});
