import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { NewRepoDialog } from '@/components/repos/NewRepoDialog';

describe('NewRepoDialog', () => {
  it('shows validation errors for empty submit and does not create', () => {
    const onCreate = vi.fn();
    render(<NewRepoDialog open onOpenChange={() => {}} onCreate={onCreate} />);
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(screen.getByText(/name is required/i)).toBeTruthy();
    expect(screen.getByText(/path is required/i)).toBeTruthy();
    expect(onCreate).not.toHaveBeenCalled();
  });

  it('calls onCreate with trimmed values for valid input', () => {
    const onCreate = vi.fn();
    render(<NewRepoDialog open onOpenChange={() => {}} onCreate={onCreate} />);
    fireEvent.change(screen.getByLabelText(/name/i), { target: { value: '  demo  ' } });
    fireEvent.change(screen.getByLabelText(/path/i), { target: { value: ' sample_repo ' } });
    fireEvent.click(screen.getByRole('button', { name: /create repository/i }));
    expect(onCreate).toHaveBeenCalledWith(
      expect.objectContaining({ name: 'demo', path: 'sample_repo' })
    );
  });
});
