import { useState } from 'react';
import type { FormEvent } from 'react';
import { Bug, LockKeyhole } from 'lucide-react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { ApiError } from '@/services/apiClient';
import { useAuth } from '@/contexts/AuthContext';

export function LoginPage() {
  const { session, loading, signIn } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const next = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? '/app';

  if (loading) return <div className="grid min-h-screen place-items-center bg-ws-bg text-xs text-ws-text-muted">Checking your session…</div>;
  if (session) return <Navigate to={next} replace />;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await signIn(email, password);
      navigate(next, { replace: true });
    } catch (reason) {
      setError(reason instanceof ApiError && reason.status === 401
        ? 'Email or password was not accepted.'
        : reason instanceof Error ? reason.message : 'Sign in could not be completed.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-ws-bg px-4 py-10">
      <section className="w-full max-w-md rounded-xl border border-ws-border bg-ws-surface p-7 shadow-ws-elevated">
        <div className="mb-7 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#2463eb]"><Bug className="h-5 w-5 text-white" /></div>
          <div><p className="text-lg font-semibold text-ws-text-primary">BugLens</p><p className="text-[10px] uppercase tracking-[.16em] text-ws-text-muted">Investigation workspace</p></div>
        </div>
        <h1 className="text-xl font-semibold text-ws-text-primary">Sign in</h1>
        <p className="mt-1 text-xs leading-5 text-ws-text-muted">Use your BugLens account to access authorized projects and review evidence.</p>
        <form className="mt-6 space-y-4" onSubmit={submit}>
          <label className="block text-xs font-medium text-ws-text-secondary">Work email
            <input type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} className="ws-input mt-1.5 w-full" />
          </label>
          <label className="block text-xs font-medium text-ws-text-secondary">Password
            <input type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} className="ws-input mt-1.5 w-full" />
          </label>
          {error && <p role="alert" className="rounded-md border border-red-900/50 bg-red-950/30 px-3 py-2 text-xs text-red-300">{error}</p>}
          <button disabled={submitting} className="flex w-full items-center justify-center gap-2 rounded-ws bg-[#2463eb] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#3678f6] disabled:cursor-not-allowed disabled:opacity-60">
            <LockKeyhole className="h-3.5 w-3.5" />{submitting ? 'Signing in…' : 'Sign in securely'}
          </button>
        </form>
        <Link to="/" className="mt-5 inline-block text-[11px] text-ws-text-muted hover:text-ws-text-primary">Back to BugLens</Link>
      </section>
    </main>
  );
}
