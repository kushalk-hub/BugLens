import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import type { AuthProject, AuthSession } from '@/services/auth';

interface AuthContextValue {
  session: AuthSession | null;
  loading: boolean;
  activeProject: AuthProject | null;
  selectProject: (projectId: string) => void;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const ACTIVE_PROJECT_KEY = 'buglens.active-project';
const LOCAL_PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const LOCAL_SESSION: AuthSession = {
  user: { id: 'buglens-local-user', email: 'local@buglens.invalid', display_name: 'Local User' },
  csrf_token: '',
  projects: [{ id: LOCAL_PROJECT_ID, name: 'Legacy BugLens Project', slug: 'legacy', role: 'ADMIN' }],
};

export function AuthProvider({
  children,
  initialSession,
}: {
  children: ReactNode;
  initialSession?: AuthSession | null;
}) {
  const [session, setSession] = useState<AuthSession | null>(initialSession === undefined ? LOCAL_SESSION : initialSession);
  const [loading] = useState(false);
  const [preferredProjectId, setPreferredProjectId] = useState(() => {
    try { return window.localStorage.getItem(ACTIVE_PROJECT_KEY) ?? ''; } catch { return ''; }
  });

  const activeProject = useMemo(() => {
    if (!session?.projects.length) return null;
    return session.projects.find((project) => project.id === preferredProjectId) ?? session.projects[0];
  }, [session, preferredProjectId]);

  const selectProject = useCallback((projectId: string) => {
    setPreferredProjectId(projectId);
    try { window.localStorage.setItem(ACTIVE_PROJECT_KEY, projectId); } catch { /* optional preference */ }
  }, []);

  const signIn = useCallback(async () => { setSession(LOCAL_SESSION); }, []);

  const signOut = useCallback(async () => { setSession(LOCAL_SESSION); }, []);

  const refreshSession = useCallback(async () => {
    setSession(LOCAL_SESSION);
  }, []);

  const value = useMemo(() => ({
    session, loading, activeProject, selectProject, signIn, signOut, refreshSession,
  }), [session, loading, activeProject, selectProject, signIn, signOut, refreshSession]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
