import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SubmitBugPage } from '@/pages/SubmitBugPage';

describe('SubmitBugPage Bauhaus markers', () => {
  it('submit button carries the press-down interaction class', () => {
    render(
      <MemoryRouter>
        <SubmitBugPage />
      </MemoryRouter>
    );
    expect(screen.getByRole('button', { name: /start investigation/i }).className).toMatch(
      /active:translate/
    );
  });
});
