import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

export function RequireAuth() {
  const { session, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="grid min-h-screen place-items-center bg-ws-bg text-xs text-ws-text-muted">Loading BugLens…</div>;
  return session ? <Outlet /> : <Navigate to="/login" replace state={{ from: location }} />;
}
