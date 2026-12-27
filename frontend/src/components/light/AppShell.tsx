import { useEffect, useRef, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { NAV_GROUPS, Sidebar, type SidebarActive } from '@/components/light/Sidebar';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { Breadcrumb, Button, ToastProvider } from '@/components/ui';
import { getHealth } from '@/services/investigations';
import { cn } from '@/lib/utils';

const EXTRA_ACTIVE: Array<{ prefix: string; id: SidebarActive }> = [
  { prefix: '/integrations', id: 'integrations' },
];

const NAV_ACTIVE: Array<{ to: string; id: SidebarActive }> = [
  ...NAV_GROUPS.flatMap((group) => group.items.map((item) => ({ to: item.to, id: item.id }))),
  ...EXTRA_ACTIVE,
];

function activeFor(pathname: string): SidebarActive {
  const match = NAV_ACTIVE
    .filter((entry) => entry.to === '/' || pathname === entry.to || pathname.startsWith(`${entry.to}/`))
    .sort((a, b) => b.to.length - a.to.length)[0];
  return match?.id ?? 'dashboard';
}

const SIDEBAR_PREF_KEY = 'buglens.sidebar-collapsed';

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem(SIDEBAR_PREF_KEY) === '1'
  );
  const [query, setQuery] = useState('');
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'degraded' | 'offline'>('checking');
  const mobileNavRef = useRef<HTMLElement>(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    let active = true;
    getHealth()
      .then((result) => {
        if (!active) return;
        setApiStatus(result.status === 'down' ? 'offline' : result.status === 'degraded' ? 'degraded' : 'online');
      })
      .catch(() => { if (active) setApiStatus('offline'); });
    return () => { active = false; };
  }, [location.pathname]);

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

  useEffect(() => {
    if (mobileOpen) {
      mobileNavRef.current?.querySelector<HTMLAnchorElement>('a')?.focus();
    }
  }, [mobileOpen]);

  const submitSearch = (event: React.FormEvent) => {
    event.preventDefault();
    navigate(query.trim() ? `/investigations?search=${encodeURIComponent(query.trim())}` : '/investigations');
  };

  const healthLabel = apiStatus === 'online' ? 'API online' : apiStatus === 'offline' ? 'API offline' : apiStatus === 'degraded' ? 'API degraded' : 'Checking API';
  const healthTone = apiStatus === 'online' ? 'bg-accent-green' : apiStatus === 'offline' ? 'bg-accent-red' : 'bg-accent-yellow';
  const active = activeFor(location.pathname);

  return (
    <div className="flex min-h-screen w-full overflow-x-hidden bg-bg-base font-body text-ink">
      <Sidebar active={active} collapsed={sidebarCollapsed} onToggle={toggleSidebar} />

      {mobileOpen && (
        <>
          <button
            type="button"
            aria-label="Close navigation overlay"
            onClick={() => setMobileOpen(false)}
            className="fixed inset-0 z-30 bg-black/50 md:hidden"
          />
          <div
            id="mobile-navigation"
            ref={mobileNavRef}
            role="dialog"
            aria-modal="true"
            aria-label="Navigation menu"
            className="fixed inset-y-0 left-0 z-40 flex w-72 max-w-[85vw] flex-col border-r-2 border-black bg-white md:hidden"
          >
            <div className="flex h-16 items-center justify-between border-b-2 border-black bg-bg-base px-4">
              <Link to="/" className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 items-center justify-center border-2 border-black bg-black font-headline text-lg font-bold text-white">B</span>
                <span className="font-headline text-lg font-bold">BugLens</span>
              </Link>
              <button type="button" onClick={() => setMobileOpen(false)} aria-label="Close navigation" className="p-1">
                <MaterialIcon name="close" />
              </button>
            </div>
            <nav aria-label="Mobile navigation" className="flex-1 overflow-y-auto p-4">
              {NAV_GROUPS.map((group) => (
                <div key={group.title} className="mb-4">
                  <p className="bl-label mb-1 px-2">{group.title}</p>
                  <div className="flex flex-col gap-1">
                    {group.items.map((item) => (
                      <Link
                        key={item.id}
                        to={item.to}
                        aria-current={active === item.id ? 'page' : undefined}
                        className={cn(
                          'flex items-center gap-2.5 border-2 px-3 py-2 font-headline text-[13px] font-semibold',
                          active === item.id
                            ? 'border-black bg-accent-yellow font-bold text-ink'
                            : 'border-transparent text-ink-secondary hover:bg-bg-hover'
                        )}
                      >
                        <MaterialIcon name={item.icon} className="text-lg" />
                        <span className="truncate">{item.label}</span>
                      </Link>
                    ))}
                  </div>
                </div>
              ))}
            </nav>
          </div>
        </>
      )}

      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex min-h-16 flex-wrap items-center gap-3 border-b-2 border-black bg-white px-4 py-2 sm:px-6">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
            className="border-2 border-transparent p-1 hover:border-black md:hidden"
          >
            <MaterialIcon name="menu" />
          </button>

          <div className="hidden min-w-0 flex-1 items-center gap-3 lg:flex">
            <span className="shrink-0 font-headline text-xs font-bold uppercase tracking-wider text-ink">BugLens</span>
            <span aria-hidden className="text-border-subtle">/</span>
            <Breadcrumb />
          </div>

          <form onSubmit={submitSearch} className="relative order-3 w-full sm:order-none sm:w-56 lg:w-64">
            <label htmlFor="global-search" className="sr-only">Search investigations</label>
            <MaterialIcon name="search" className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[18px] text-ink-muted" />
            <input
              id="global-search"
              type="search"
              placeholder="Search investigations…"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="bl-input h-9 pl-9 pr-12 text-xs"
            />
            <kbd className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 border border-border-subtle bg-bg-base px-1 font-mono text-[10px] text-ink-muted">⌘K</kbd>
          </form>

          <div className="flex shrink-0 items-center gap-2">
            <span
              className="inline-flex items-center gap-2 border border-border-subtle bg-bg-base px-2.5 py-1.5"
              title="Live backend /api/v1/health status"
            >
              <span aria-hidden className={cn('h-2 w-2 rounded-full border border-black', healthTone)} />
              <span className="font-mono text-[11px] font-bold uppercase text-ink">{healthLabel}</span>
            </span>
            <Button variant="primary" size="sm" onClick={() => navigate('/submit')} className="hidden sm:inline-flex">
              <MaterialIcon name="add" className="text-base" />
              Triage Bug
            </Button>
          </div>
        </header>

        <main className="min-w-0 flex-1">
          <ToastProvider>
            <Outlet />
          </ToastProvider>
        </main>

        <footer className="mt-auto border-t border-border-subtle bg-white px-4 py-3 sm:px-6">
          <div className="flex flex-col items-center justify-between gap-1 font-body text-[11px] text-ink-muted sm:flex-row">
            <span className="font-bold uppercase tracking-wider">BugLens · Engineering Investigation Platform</span>
            <span>© {new Date().getFullYear()} BugLens</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
