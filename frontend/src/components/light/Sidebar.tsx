import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { MaterialIcon } from './MaterialIcon';

export type SidebarActive = 'repositories' | 'canvas' | 'reports' | 'metrics' | 'settings';

const items: Array<{ id: SidebarActive; to: string; icon: string; label: string }> = [
  { id: 'repositories', to: '/repositories', icon: 'folder_copy', label: 'Repositories' },
  { id: 'canvas', to: '/investigations', icon: 'hub', label: 'Investigation Canvas' },
  { id: 'reports', to: '/reports', icon: 'assignment', label: 'Evidence Reports' },
  { id: 'metrics', to: '/metrics', icon: 'analytics', label: 'Metrics' },
  { id: 'settings', to: '/settings', icon: 'settings', label: 'Settings' },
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
      className={cn(
        'flex shrink-0 flex-col justify-between border-r-2 border-black bg-white transition-[width] duration-150 max-md:hidden sticky top-0 h-screen overflow-y-auto',
        collapsed ? 'w-16' : 'w-64'
      )}
    >
      <div className="flex flex-col">
        <div className={cn('flex h-16 items-center border-b-2 border-black bg-[#f5f0e8]', collapsed ? 'flex-col justify-center gap-2 px-1' : 'justify-between px-5')}>
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center border border-black bg-black font-headline text-lg font-bold text-white shadow-[2px_2px_0px_#000000]">
              B
            </div>
            {!collapsed && (
              <span className="font-headline text-xl font-bold tracking-tight text-black">BugLens</span>
            )}
          </div>
          {!collapsed && (
            <span className="border-2 border-black bg-[#ffcc00] px-2 py-0.5 font-mono text-[11px] font-bold shadow-[1.5px_1.5px_0px_#000000]">
              v0.1.0
            </span>
          )}
          {onToggle && (
            <button
              type="button"
              onClick={onToggle}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className="flex h-7 w-7 items-center justify-center border-2 border-black bg-white shadow-[1.5px_1.5px_0px_#000000] transition-all hover:bg-[#ffcc00] active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
            >
              <MaterialIcon name={collapsed ? 'chevron_right' : 'chevron_left'} className="text-base" />
            </button>
          )}
        </div>
        <nav aria-label="Main Navigation" className={cn('flex flex-col gap-1.5', collapsed ? 'items-center p-2' : 'p-4')}>
          {items.map((item) => {
            const isActive = item.id === active;
            return (
              <NavLink
                key={item.id}
                to={item.to}
                title={item.label}
                className={cn(
                  'flex items-center border-2 font-headline text-sm transition-all',
                  collapsed ? 'h-10 w-10 justify-center p-0' : 'justify-between px-3.5 py-2.5',
                  isActive
                    ? 'border-black bg-[#ffcc00] font-bold text-black shadow-brutal'
                    : 'border-transparent font-semibold text-[#4a4a4a] hover:border-black hover:bg-black/5 hover:text-black'
                )}
              >
                <span className="flex items-center gap-2.5">
                  <MaterialIcon name={item.icon} />
                  {!collapsed && <span>{item.label}</span>}
                </span>
                {isActive && !collapsed && <span className="h-2 w-2 rounded-full bg-black" />}
              </NavLink>
            );
          })}
        </nav>
      </div>
      <div className={cn('flex items-center border-t-2 border-black bg-white', collapsed ? 'justify-center p-2' : 'justify-between p-4')}>
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center border-2 border-black bg-white font-headline text-sm font-bold text-black shadow-brutal-sm">
            BL
          </div>
          {!collapsed && (
            <div className="flex min-w-0 flex-col">
              <span className="truncate font-headline text-xs font-bold text-black">Local demo build</span>
              <span className="font-mono text-[10px] uppercase text-[#666]">No sign-in</span>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
