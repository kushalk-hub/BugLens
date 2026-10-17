import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Sidebar, type SidebarActive } from '@/components/light/Sidebar';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { cn } from '@/lib/utils';

const PATH_ACTIVE: Array<{ prefix: string; id: SidebarActive }> = [
  { prefix: '/repositories', id: 'repositories' },
  { prefix: '/submit', id: 'canvas' },
  { prefix: '/investigations', id: 'canvas' },
  { prefix: '/graph', id: 'canvas' },
  { prefix: '/reports', id: 'reports' },
  { prefix: '/metrics', id: 'metrics' },
  { prefix: '/settings', id: 'settings' },
];

function activeFor(pathname: string): SidebarActive {
  const hit = PATH_ACTIVE.find((p) => pathname === p.prefix || pathname.startsWith(`${p.prefix}/`));
  return hit?.id ?? 'repositories';
}

const SIDEBAR_PREF_KEY = 'buglens.sidebar-collapsed';

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem(SIDEBAR_PREF_KEY) === '1'
  );
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  const toggleSidebar = () => {
    setSidebarCollapsed((collapsed) => {
      const next = !collapsed;
      localStorage.setItem(SIDEBAR_PREF_KEY, next ? '1' : '0');
      return next;
    });
  };

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        document.getElementById('global-search')?.focus();
      }
      if (e.key === 'Escape') setMobileOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const submitSearch = (event: React.FormEvent) => {
    event.preventDefault();
    navigate(query.trim() ? `/investigations?search=${encodeURIComponent(query.trim())}` : '/investigations');
  };

  return (
    <div className="flex min-h-screen w-full bg-[#f5f0e8] font-body text-black">
      <Sidebar active={activeFor(location.pathname)} collapsed={sidebarCollapsed} onToggle={toggleSidebar} />

      {mobileOpen && (
        <button aria-label="Close navigation" onClick={() => setMobileOpen(false)} className="fixed inset-0 z-30 bg-black/60 md:hidden" />
      )}
      <div
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r-2 border-black bg-white transition-transform md:hidden',
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center justify-between border-b-2 border-black px-4">
          <span className="font-headline text-lg font-bold">BugLens</span>
          <button onClick={() => setMobileOpen(false)} aria-label="Close navigation">
            <MaterialIcon name="close" />
          </button>
        </div>
        <nav className="flex flex-col gap-1.5 p-4 font-headline text-sm font-semibold">
          <Link to="/repositories" className="border-2 border-transparent px-3 py-2 hover:border-black">Repositories</Link>
          <Link to="/investigations" className="border-2 border-transparent px-3 py-2 hover:border-black">Investigation Canvas</Link>
          <Link to="/reports" className="border-2 border-transparent px-3 py-2 hover:border-black">Evidence Reports</Link>
          <Link to="/metrics" className="border-2 border-transparent px-3 py-2 hover:border-black">Metrics</Link>
          <Link to="/settings" className="border-2 border-transparent px-3 py-2 hover:border-black">Settings</Link>
        </nav>
      </div>

      <div className="flex min-h-screen flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b-2 border-black bg-white px-4 sm:px-8">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} aria-label="Open navigation" className="rounded border-2 border-transparent p-1 hover:border-black md:hidden">
              <MaterialIcon name="menu" />
            </button>
            <form onSubmit={submitSearch} className="relative">
              <MaterialIcon name="search" className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[18px]" />
              <input
                id="global-search"
                type="text"
                placeholder="Search commands or files..."
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="h-9 border-2 border-black bg-[#f5f0e8] px-3 py-1.5 pl-9 font-body text-xs text-black placeholder:text-[#777] focus:bg-white focus:outline-none"
              />
            </form>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-2 border-2 border-black bg-white px-3 py-1 shadow-brutal-sm sm:inline-flex">
              <span className="h-2.5 w-2.5 animate-pulse rounded-full border border-black bg-[#10b981]" />
              <span className="font-headline text-xs font-bold">SYSTEM READY</span>
            </span>
            <button
              onClick={() => navigate('/submit')}
              className="border-2 border-black bg-[#ffcc00] px-4 py-1.5 font-headline text-xs font-bold uppercase tracking-wider shadow-brutal transition-all hover:translate-x-[1px] hover:translate-y-[1px] hover:shadow-brutal-sm active:translate-x-[2px] active:translate-y-[2px] active:shadow-none"
            >
              + Triage Bug
            </button>
          </div>
        </header>
        <main className="flex-1">
          <Outlet />
        </main>
        <footer className="mt-auto border-t-2 border-black bg-white px-8 py-3">
          <div className="flex flex-col items-center justify-between gap-2 font-body text-xs text-[#555] sm:flex-row">
            <span className="font-bold uppercase tracking-wider">BugLens demo build</span>
            <span>© 2025 BugLens Inc.</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
