import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { MaterialIcon } from './MaterialIcon';

export type SidebarActive =
  | 'dashboard'
  | 'canvas'
  | 'history'
  | 'duplicates'
  | 'crash'
  | 'reports'
  | 'graph'
  | 'verification'
  | 'risk'
  | 'observability'
  | 'repositories'
  | 'metrics'
  | 'integrations'
  | 'settings';

interface NavItem {
  id: SidebarActive;
  to: string;
  icon: string;
  label: string;
}

export const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: 'Workspace',
    items: [
      { id: 'dashboard', to: '/', icon: 'dashboard', label: 'Dashboard' },
      { id: 'canvas', to: '/submit', icon: 'bug_report', label: 'Investigation Canvas' },
      { id: 'history', to: '/investigations', icon: 'history', label: 'Investigation History' },
      { id: 'duplicates', to: '/duplicates', icon: 'content_copy', label: 'Duplicate Detection' },
      { id: 'graph', to: '/graph', icon: 'account_tree', label: 'Code Dependency Graph' },
      { id: 'reports', to: '/reports', icon: 'assignment', label: 'Historical Knowledge Base' },
    ],
  },
  {
    title: 'Engineering',
    items: [
      { id: 'verification', to: '/test-verification', icon: 'verified', label: 'Fix Verification' },
      { id: 'risk', to: '/release-risk', icon: 'gavel', label: 'Release Risk' },
      { id: 'crash', to: '/crash-testing', icon: 'bug_report', label: 'Crash Testing' },
      { id: 'repositories', to: '/repositories', icon: 'folder_copy', label: 'Repositories' },
    ],
  },
  {
    title: 'Observability',
    items: [
      { id: 'observability', to: '/observability', icon: 'monitoring', label: 'Monitoring & Logs' },
      { id: 'metrics', to: '/metrics', icon: 'analytics', label: 'Metrics' },
    ],
  },
  {
    title: 'System',
    items: [
      { id: 'integrations', to: '/integrations', icon: 'hub', label: 'Integrations' },
      { id: 'settings', to: '/settings', icon: 'settings', label: 'Settings' },
    ],
  },
];

export interface SidebarProps {
  active: SidebarActive;
  collapsed?: boolean;
  onToggle?: () => void;
}

export function Sidebar({ active, collapsed = false, onToggle }: SidebarProps) {
  return (
    <aside
      data-collapsed={collapsed || undefined}
      aria-label="Primary navigation"
      className={cn(
        'sticky top-0 flex h-screen shrink-0 flex-col justify-between border-r-2 border-black bg-white transition-[width] duration-150 max-md:hidden',
        collapsed ? 'w-16' : 'w-64'
      )}
    >
      <div className="flex min-h-0 flex-1 flex-col">
        <div className={cn('flex h-16 shrink-0 items-center border-b-2 border-black bg-bg-base', collapsed ? 'justify-center px-1' : 'justify-between px-5')}>
          {!collapsed && (
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center border-2 border-black bg-black font-headline text-lg font-bold text-white">
                B
              </div>
              <span className="font-headline text-xl font-bold tracking-tight text-ink">BugLens</span>
            </div>
          )}
          {collapsed && (
            <div className="flex h-9 w-9 items-center justify-center border-2 border-black bg-black font-headline text-lg font-bold text-white" aria-hidden>
              B
            </div>
          )}
          {!collapsed && (
            <span className="border border-black bg-accent-yellow px-2 py-0.5 font-mono text-[11px] font-bold text-ink">v0.1.0</span>
          )}
        </div>

        <nav aria-label="Main Navigation" className={cn('flex-1 overflow-y-auto bl-scroll', collapsed ? 'flex flex-col items-center gap-3 p-2' : 'flex flex-col gap-4 p-3')}>
          {NAV_GROUPS.map((group) => (
            <div key={group.title} className={cn('flex flex-col', collapsed ? 'items-center gap-1.5' : 'gap-1')}>
              {!collapsed && (
                <div className="px-2.5 py-1 bl-label">{group.title}</div>
              )}
              {collapsed && <div aria-hidden className="my-0.5 h-px w-8 bg-border-subtle" />}
              {group.items.map((item) => {
                const isActive = item.id === active;
                return (
                  <NavLink
                    key={item.id}
                    to={item.to}
                    end={item.to === '/'}
                    title={collapsed ? item.label : undefined}
                    aria-label={collapsed ? item.label : undefined}
                    aria-current={isActive ? 'page' : undefined}
                    className={cn(
                      'flex items-center border-2 font-headline text-[13px] transition-colors',
                      collapsed ? 'h-10 w-10 justify-center p-0' : 'justify-between px-2.5 py-2',
                      isActive
                        ? 'border-black bg-accent-yellow font-bold text-ink shadow-brutal-sm'
                        : 'border-transparent font-semibold text-ink-secondary hover:border-border-subtle hover:bg-bg-hover hover:text-ink'
                    )}
                  >
                    <span className="flex min-w-0 items-center gap-2.5">
                      <MaterialIcon name={item.icon} className="shrink-0 text-lg" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </span>
                    {isActive && !collapsed && <span aria-hidden className="h-2 w-2 shrink-0 rounded-full bg-ink" />}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      <div className="shrink-0 border-t-2 border-black bg-white">
        {onToggle && (
          <div className={cn('flex border-b border-border-subtle', collapsed ? 'justify-center p-2' : 'justify-end px-4 py-2')}>
            <button
              type="button"
              onClick={onToggle}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className="flex h-7 w-7 items-center justify-center border-2 border-black bg-white transition-colors hover:bg-accent-yellow"
            >
              <MaterialIcon name={collapsed ? 'chevron_right' : 'chevron_left'} className="text-base" />
            </button>
          </div>
        )}
        <div className={cn('flex items-center gap-2.5 py-3', collapsed ? 'justify-center px-1' : 'px-4')}>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center border border-black bg-bg-base font-mono text-[11px] font-bold text-ink">BL</div>
          {!collapsed && (
            <div className="flex min-w-0 flex-col">
              <span className="truncate font-headline text-xs font-bold text-ink">Local GPT-2 build</span>
              <span className="font-mono text-[10px] uppercase text-ink-muted">No cloud fallback</span>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
