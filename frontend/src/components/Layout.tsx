import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bug,
  CopyCheck,
  LayoutDashboard,
  Search,
  Network,
  FlaskConical,
  FileBarChart2,
  Plug,
  Settings,
  ShieldAlert,
  ChevronLeft,
  ChevronRight,
  Plus,
  Bell,
  HelpCircle,
  Menu,
  X,
  ExternalLink,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface NavItem {
  to: string;
  icon: React.ReactNode;
  label: string;
  end?: boolean;
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

const navGroups: NavGroup[] = [
  {
    label: 'Overview',
    items: [
      { to: '/app', icon: <LayoutDashboard className="w-4 h-4" />, label: 'Dashboard', end: true },
    ],
  },
  {
    label: 'Investigation',
    items: [
      { to: '/submit', icon: <Plus className="w-4 h-4" />, label: 'New Investigation' },
      { to: '/investigations', icon: <Search className="w-4 h-4" />, label: 'All Investigations' },
      { to: '/duplicates', icon: <CopyCheck className="w-4 h-4" />, label: 'Duplicate Detection' },
      { to: '/reports', icon: <FileBarChart2 className="w-4 h-4" />, label: 'Investigation Reports' },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/graph', icon: <Network className="w-4 h-4" />, label: 'Code Intelligence' },
      { to: '/observability', icon: <Activity className="w-4 h-4" />, label: 'Observability' },
      { to: '/release-risk', icon: <ShieldAlert className="w-4 h-4" />, label: 'Release Risk' },
    ],
  },
  {
    label: 'Validation',
    items: [
      { to: '/crash-testing', icon: <Bug className="w-4 h-4" />, label: 'Crash Testing' },
      { to: '/test-verification', icon: <FlaskConical className="w-4 h-4" />, label: 'Fix Verification' },
    ],
  },
  {
    label: 'System',
    items: [
      { to: '/integrations', icon: <Plug className="w-4 h-4" />, label: 'Integrations' },
      { to: '/settings', icon: <Settings className="w-4 h-4" />, label: 'Settings' },
    ],
  },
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
    <div className="flex h-screen w-full overflow-hidden bg-ws-bg font-sans">
      {/* Sidebar */}
      <aside
        className={cn(
          'flex flex-col border-r border-white/10 bg-[#10213f] transition-all duration-[240ms] shrink-0',
          collapsed ? 'w-16' : 'w-64'
        )}
      >
        {/* Logo */}
        <div className="flex h-14 items-center justify-between px-3 border-b border-white/10 shrink-0">
          {!collapsed && (
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-7 h-7 rounded-ws bg-[#2463eb] flex items-center justify-center shrink-0">
                <Bug className="w-4 h-4 text-white" />
              </div>
              <div className="min-w-0">
                <span className="text-sm font-semibold text-white leading-none block">BugLens</span>
                <span className="text-[9px] text-slate-300 uppercase tracking-widest leading-none">AI Bug Intelligence</span>
              </div>
            </div>
          )}
          {collapsed && (
            <div className="w-7 h-7 rounded-ws bg-[#2463eb] flex items-center justify-center shrink-0 mx-auto">
              <Bug className="w-4 h-4 text-white" />
            </div>
          )}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className={cn(
              'p-1.5 rounded-ws-sm text-slate-300 hover:text-white hover:bg-white/10 transition-all duration-[120ms]',
              collapsed && 'absolute left-14 top-4 z-10 bg-[#10213f] border border-white/15'
            )}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto px-2 py-2 space-y-4" aria-label="Main navigation">
          {navGroups.map((group) => (
            <div key={group.label} className="space-y-1">
              {!collapsed && <p className="px-3 pt-1 text-[9px] font-bold uppercase tracking-[0.12em] text-slate-400">{group.label}</p>}
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  title={collapsed ? item.label : undefined}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2.5 rounded-ws px-3 py-2 text-xs font-medium transition-colors',
                      isActive ? 'bg-[#2463eb] text-white' : 'text-slate-200 hover:bg-white/10 hover:text-white',
                      collapsed && 'justify-center px-0'
                    )
                  }
                >
                  {item.icon}
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        {/* Bottom */}
        <div className="border-t border-white/10 px-2 py-2 space-y-1">
          <Link
            to="/landing"
            className={cn(
              'flex items-center gap-2.5 rounded-ws px-3 py-2 text-xs text-slate-300 hover:text-white hover:bg-white/10',
              collapsed && 'justify-center'
            )}
            title="Product site"
          >
            <ExternalLink className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Product site</span>}
          </Link>
          <button
            className={cn(
              'flex items-center gap-2.5 rounded-ws px-3 py-2 text-xs text-slate-300 hover:text-white hover:bg-white/10',
              collapsed && 'justify-center'
            )}
            title="Help"
          >
            <HelpCircle className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Help</span>}
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <button
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-30 bg-black/30 md:hidden"
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-white/10 bg-[#10213f] shadow-ws-elevated transition-transform md:hidden',
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-white/10 px-4">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-ws bg-[#2463eb] text-white">
              <Bug className="h-4 w-4" />
            </div>
            <span className="text-sm font-semibold text-white">BugLens</span>
          </div>
          <button onClick={() => setMobileOpen(false)} aria-label="Close navigation" className="text-ws-text-muted hover:text-ws-text-primary">
            <X className="h-4 w-4" />
          </button>
        </div>
        <Link to="/submit" className="mx-3 mt-3 flex items-center gap-2 rounded-ws border border-[#3678f6] bg-[#2463eb] px-3 py-2 text-xs font-medium text-white hover:bg-[#3678f6]">
          <Plus className="h-4 w-4" />
          New investigation
        </Link>
        <nav className="space-y-4 overflow-y-auto px-2 py-3">
          {navGroups.map((group) => (
            <div key={group.label} className="space-y-1">
              <p className="px-3 pt-1 text-[9px] font-bold uppercase tracking-[0.12em] text-slate-400">{group.label}</p>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2.5 rounded-ws px-3 py-2 text-xs transition-colors',
                      isActive ? 'bg-[#2463eb] text-white' : 'text-slate-200 hover:bg-white/10 hover:text-white'
                    )
                  }
                >
                  {item.icon}
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>

      {/* Main */}
      <div className="flex flex-col flex-1 min-w-0 overflow-hidden">
        {/* Top bar */}
        <header className="flex h-14 items-center justify-between border-b border-ws-border bg-ws-surface px-4 md:px-5 shrink-0">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
              className="rounded-ws-sm p-1.5 text-ws-text-muted hover:bg-ws-hover hover:text-ws-text-primary md:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>

            {/* Search */}
            <form onSubmit={submitSearch} className="relative hidden md:flex">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-ws-text-faint" aria-hidden="true" />
              <input
                type="search"
                placeholder="Search investigations..."
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="ws-input ws-input-sm w-[200px] sm:w-[260px] md:w-[300px] pl-9 pr-9 bg-ws-bg border-ws-border-subtle"
                aria-label="Search investigations"
              />
            </form>
          </div>

          <div className="flex items-center gap-2">
            <Link to="/submit" className="hidden sm:inline-flex items-center gap-1.5 rounded-ws bg-[#2463eb] px-3 py-2 text-xs font-semibold text-white hover:bg-[#3678f6]">
              <Plus className="h-3.5 w-3.5" />
              New Investigation
            </Link>

            {/* Notifications */}
            <button
              className="p-1.5 rounded-ws-sm text-ws-text-muted hover:text-ws-text-primary hover:bg-ws-hover transition-all duration-[120ms] relative"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
            </button>

          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto bg-ws-bg">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
