import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Bug,
  Search,
  GitBranch,
  Network,
  FlaskConical,
  FileBarChart2,
  Plug,
  Settings,
  ChevronLeft,
  ChevronRight,
  Plus,
  Bell,
  Menu,
  X,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface NavItem {
  to: string;
  icon: React.ReactNode;
  label: string;
  end?: boolean;
}

const navItems: NavItem[] = [
  { to: '/', icon: <LayoutDashboard className="w-4 h-4" />, label: 'Overview', end: true },
  { to: '/submit', icon: <Bug className="w-4 h-4" />, label: 'Triage Bug' },
  { to: '/investigations', icon: <Search className="w-4 h-4" />, label: 'Investigations' },
  { to: '/repositories', icon: <GitBranch className="w-4 h-4" />, label: 'Repositories' },
  { to: '/graph', icon: <Network className="w-4 h-4" />, label: 'Code Intelligence' },
  { to: '/test-verification', icon: <FlaskConical className="w-4 h-4" />, label: 'Test Verification' },
  { to: '/reports', icon: <FileBarChart2 className="w-4 h-4" />, label: 'Reports' },
  { to: '/integrations', icon: <Plug className="w-4 h-4" />, label: 'Integrations' },
  { to: '/settings', icon: <Settings className="w-4 h-4" />, label: 'Settings' },
];

export function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => { setMobileOpen(false); }, [location.pathname]);

  const submitSearch = (event: React.FormEvent) => {
    event.preventDefault();
    navigate(query.trim() ? `/investigations?search=${encodeURIComponent(query.trim())}` : '/investigations');
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-bg-base font-sans">
      {/* Sidebar */}
      <aside
        className={cn(
          'flex flex-col border-r border-border bg-bg-surface transition-all duration-300 shrink-0',
          collapsed ? 'w-14' : 'w-56'
        )}
      >
        {/* Logo */}
        <div className="flex h-14 items-center justify-between px-3 border-b border-border shrink-0">
          {!collapsed ? (
            <div className="flex items-center gap-2 min-w-0">
              <div className="w-6 h-6 rounded bg-accent-green flex items-center justify-center shrink-0 shadow-glow-green-sm">
                <span className="text-xs font-bold text-bg-base">B</span>
              </div>
              <span className="text-sm font-bold text-text-primary leading-none">BugLens</span>
              <span className="rounded border border-border bg-bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-text-muted">
                v0.1.0
              </span>
            </div>
          ) : (
            <div className="w-6 h-6 rounded bg-accent-green flex items-center justify-center shrink-0 shadow-glow-green-sm mx-auto">
              <span className="text-xs font-bold text-bg-base">B</span>
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className={cn(
              'p-1 rounded text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors',
              collapsed && 'absolute left-10 top-4 z-10 bg-bg-surface border border-border shadow-card'
            )}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="w-3 h-3" /> : <ChevronLeft className="w-3 h-3" />}
          </button>
        </div>

        {/* New Investigation CTA */}
        <div className="px-2 pt-3 pb-2">
          <button
            onClick={() => navigate('/submit')}
            className={cn(
              'w-full flex items-center gap-2 rounded-md bg-accent-green/10 border border-accent-green/25 text-accent-green text-xs font-medium hover:bg-accent-green/20 hover:border-accent-green/40 transition-all active:translate-x-[1px] active:translate-y-[1px]',
              collapsed ? 'justify-center p-2' : 'px-3 py-2'
            )}
          >
            <Plus className="w-3.5 h-3.5 shrink-0" />
            {!collapsed && <span>New Investigation</span>}
          </button>
        </div>

        {/* Nav */}
        <nav aria-label="Main Navigation" className="flex-1 overflow-y-auto px-2 py-1 space-y-0.5">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              title={collapsed ? item.label : undefined}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-2.5 rounded-md px-2 py-2 text-xs font-medium transition-all group active:translate-x-[1px] active:translate-y-[1px]',
                  isActive
                    ? 'bg-accent-green/10 text-accent-green border-l-2 border-accent-green pl-1.5'
                    : 'text-text-secondary hover:text-text-primary hover:bg-bg-hover border-l-2 border-transparent pl-1.5',
                  collapsed && 'justify-center px-0 pl-0'
                )
              }
            >
              {({ isActive }) => (
                <>
                  {item.icon}
                  {!collapsed && <span className="truncate">{item.label}</span>}
                  {!collapsed && isActive && <span className="ml-auto w-1.5 h-1.5 rounded-full bg-accent-green shrink-0" />}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Bottom build block (neutral: no fake identity) */}
        <div className="border-t border-border px-2 py-2">
          {!collapsed && (
            <div className="rounded border border-border bg-bg-base px-2 py-1.5 font-mono text-[10px] text-text-muted">
              Local demo build
            </div>
          )}
        </div>
      </aside>

      {mobileOpen && <button aria-label="Close navigation" onClick={() => setMobileOpen(false)} className="fixed inset-0 z-30 bg-black/60 md:hidden" />}
      <aside className={cn('fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-bg-surface shadow-2xl transition-transform md:hidden', mobileOpen ? 'translate-x-0' : '-translate-x-full')}>
        <div className="flex h-14 items-center justify-between border-b border-border px-4"><div className="flex items-center gap-2"><div className="flex h-7 w-7 items-center justify-center rounded bg-accent-green text-bg-base font-bold">B</div><span className="text-sm font-semibold text-text-primary">BugLens</span></div><button onClick={() => setMobileOpen(false)} aria-label="Close navigation" className="text-text-muted"><X className="h-4 w-4"/></button></div>
        <button onClick={() => navigate('/submit')} className="mx-3 mt-3 flex items-center gap-2 rounded-md border border-accent-green/25 bg-accent-green/10 px-3 py-2 text-xs font-medium text-accent-green"><Plus className="h-4 w-4"/>New investigation</button>
        <nav className="space-y-1 px-2 py-3">{navItems.map((item) => <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => cn('flex items-center gap-3 rounded-md px-3 py-2.5 text-xs transition', isActive ? 'bg-accent-green/10 text-accent-green' : 'text-text-secondary hover:bg-bg-hover hover:text-text-primary')}>{item.icon}{item.label}</NavLink>)}</nav>
      </aside>

      {/* Main */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        {/* Top bar */}
        <header className="flex h-14 items-center justify-between border-b border-border bg-bg-surface px-4 shrink-0">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} aria-label="Open navigation" className="rounded p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary md:hidden"><Menu className="h-4 w-4"/></button>
            <form onSubmit={submitSearch} className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-muted" />
              <input
                type="text"
                placeholder="Search your reports..."
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="h-8 w-40 rounded-md border border-border bg-bg-base pl-8 pr-3 text-xs text-text-secondary placeholder:text-text-muted focus:outline-none focus:border-accent-green/50 focus:ring-1 focus:ring-accent-green/20 transition-colors sm:w-56"
              />
            </form>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate('/submit')}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-md bg-purple-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-purple-400 transition-all active:translate-x-[1px] active:translate-y-[1px] active:shadow-none"
            >
              <Plus className="w-3.5 h-3.5" /> Triage Bug
            </button>
            <div className="flex items-center gap-1.5 text-xs text-text-muted bg-bg-base border border-border rounded-full px-2.5 py-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              <span>API status in overview</span>
            </div>
            <button className="p-1.5 rounded text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors relative">
              <Bell className="w-4 h-4" />
            </button>
            <div className="w-7 h-7 rounded-full bg-accent-green/20 border border-accent-green/30 flex items-center justify-center text-[10px] font-bold text-accent-green uppercase">
              BL
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto bg-bg-base">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
