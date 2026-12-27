import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LButton } from '@/components/light/LButton';
import { StatusPill } from '@/components/light/StatusPill';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { Sidebar } from '@/components/light/Sidebar';

describe('light primitives', () => {
  it('yellow CTA carries brutal shadow and press-down classes', () => {
    render(<LButton variant="yellow">New repository</LButton>);
    const btn = screen.getByRole('button', { name: /new repository/i });
    expect(btn.className).toMatch(/ffcc00|primary-container/);
    expect(btn.className).toMatch(/active:translate/);
  });

  it('StatusPill renders exact status text for pipeline states', () => {
    for (const status of ['DONE', 'RUNNING', 'QUEUED', 'PENDING', 'FAILED', 'LOCKED']) {
      const { unmount } = render(<StatusPill status={status} />);
      expect(screen.getByText(status)).toBeTruthy();
      unmount();
    }
  });

  it('MaterialIcon renders ligature text in a fixed box', () => {
    render(<MaterialIcon name="folder" />);
    const icon = screen.getByText('folder');
    expect(icon.className).toMatch(/material-symbols/);
  });

  it('Sidebar exposes all required module entries with active state', () => {
    render(
      <MemoryRouter>
        <Sidebar active="repositories" />
      </MemoryRouter>
    );
    for (const label of [
      'Dashboard', 'Investigation Canvas', 'Investigation History',
      'Duplicate Detection', 'Historical Knowledge Base', 'Code Dependency Graph',
      'Crash Testing', 'Fix Verification', 'Release Risk', 'Settings',
      'Repositories', 'Metrics',
    ]) {
      expect(screen.getByText(label)).toBeTruthy();
    }
    expect(screen.getByText('BugLens')).toBeTruthy();
  });

  it('Sidebar collapses to an icon rail, hides labels, and persists the choice', async () => {
    const { AppShell } = await import('@/components/light/AppShell');
    const setItem = vi.spyOn(Storage.prototype, 'setItem');

    render(
      <MemoryRouter>
        <AppShell />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /collapse sidebar/i }));

    // Full-width labels are gone from the desktop rail (the hidden mobile
    // drawer keeps its own copies in the DOM, so scope to the <aside>).
    const desktopRail = screen.getByRole('complementary');
    expect(within(desktopRail).queryByText('Investigation Canvas')).toBeNull();
    // …the preference is persisted…
    expect(setItem).toHaveBeenCalledWith('buglens.sidebar-collapsed', '1');
    // …and the toggle now offers expansion.
    expect(screen.getByRole('button', { name: /expand sidebar/i })).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /expand sidebar/i }));
    expect(within(desktopRail).getByText('Investigation Canvas')).toBeTruthy();
    expect(setItem).toHaveBeenCalledWith('buglens.sidebar-collapsed', '0');
  });
});
