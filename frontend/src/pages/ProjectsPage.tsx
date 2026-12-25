import { FormEvent, useState } from 'react';
import { FolderKanban, Plus, UserPlus } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { addProjectMember, createProject, createUser } from '@/services/auth';
import type { ProjectRole } from '@/services/auth';

const ROLES: ProjectRole[] = ['PROJECT_MANAGER', 'DEVELOPER', 'QA_ENGINEER', 'VIEWER'];

export function ProjectsPage() {
  const { session, activeProject, refreshSession, selectProject } = useAuth();
  const [projectName, setProjectName] = useState('');
  const [projectSlug, setProjectSlug] = useState('');
  const [memberEmail, setMemberEmail] = useState('');
  const [memberRole, setMemberRole] = useState<ProjectRole>('DEVELOPER');
  const [newUserName, setNewUserName] = useState('');
  const [newUserEmail, setNewUserEmail] = useState('');
  const [newUserPassword, setNewUserPassword] = useState('');
  const [newUserRole, setNewUserRole] = useState<ProjectRole>('DEVELOPER');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  const canManageMembers = Boolean(activeProject && ['ADMIN', 'PROJECT_MANAGER'].includes(activeProject.role));
  const canManageUsers = Boolean(session?.projects.some((project) => project.slug === 'legacy' && project.role === 'ADMIN'));
  const canCreateProjects = canManageUsers;

  async function submitProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage('');
    try {
      const created = await createProject(projectName, projectSlug);
      await refreshSession();
      selectProject(created.id);
      setProjectName(''); setProjectSlug('');
      setMessage(`Project “${created.name}” created and selected.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not create project.'); }
    finally { setBusy(false); }
  }

  async function submitExistingMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!activeProject) return;
    setBusy(true); setMessage('');
    try {
      await addProjectMember(activeProject.id, memberEmail, memberRole);
      setMemberEmail('');
      setMessage(`Project access updated for ${memberEmail}.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not update project membership.'); }
    finally { setBusy(false); }
  }

  async function submitNewUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!activeProject) return;
    setBusy(true); setMessage('');
    try {
      await createUser(newUserEmail, newUserName, newUserPassword);
      await addProjectMember(activeProject.id, newUserEmail, newUserRole);
      setNewUserName(''); setNewUserEmail(''); setNewUserPassword('');
      setMessage(`Account created and added to ${activeProject.name}.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Could not create the account and membership.'); }
    finally { setBusy(false); }
  }

  return <div className="mx-auto max-w-5xl space-y-5 p-5 md:p-7">
    <header><div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-[.18em] text-accent-green"><FolderKanban className="h-3.5 w-3.5"/>Access control</div><h1 className="text-2xl font-semibold text-text-primary">Projects and members</h1><p className="mt-1 text-xs text-text-muted">Project access is enforced by the backend for every investigation and report.</p></header>
    {message && <p role="status" className="rounded border border-border bg-bg-card px-3 py-2 text-xs text-text-secondary">{message}</p>}
    <section className="rounded-lg border border-border bg-bg-card p-4">
      <h2 className="text-sm font-semibold text-text-primary">Your projects</h2>
      <div className="mt-3 divide-y divide-border">{session?.projects.map((project) => <div key={project.id} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0"><div><p className="text-xs font-medium text-text-primary">{project.name}</p><p className="mt-0.5 font-mono text-[10px] text-text-muted">{project.slug} · {project.role.replace('_', ' ')}</p></div><button onClick={() => selectProject(project.id)} disabled={activeProject?.id === project.id} className="rounded border border-border px-2.5 py-1.5 text-[10px] text-text-secondary hover:bg-bg-elevated disabled:opacity-50">{activeProject?.id === project.id ? 'Selected' : 'Switch to project'}</button></div>)}</div>
    </section>
    {canCreateProjects && <section className="rounded-lg border border-border bg-bg-card p-4"><div className="mb-3 flex items-center gap-2"><Plus className="h-4 w-4 text-accent-green"/><h2 className="text-sm font-semibold text-text-primary">Create a project</h2></div><form onSubmit={submitProject} className="grid gap-3 md:grid-cols-[1fr_1fr_auto]"><label className="text-[10px] text-text-muted">Project name<input required maxLength={120} value={projectName} onChange={(event) => setProjectName(event.target.value)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><label className="text-[10px] text-text-muted">Project slug<input required pattern="[a-z0-9]+(?:-[a-z0-9]+)*" maxLength={64} value={projectSlug} onChange={(event) => setProjectSlug(event.target.value)} placeholder="payments-api" className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><button disabled={busy} className="self-end rounded bg-accent-green px-3 py-2 text-xs font-semibold text-bg-base disabled:opacity-50">Create project</button></form></section>}
    {canManageMembers && activeProject && <section className="rounded-lg border border-border bg-bg-card p-4"><div className="mb-3 flex items-center gap-2"><UserPlus className="h-4 w-4 text-accent-green"/><h2 className="text-sm font-semibold text-text-primary">Add an existing account to {activeProject.name}</h2></div><form onSubmit={submitExistingMember} className="grid gap-3 md:grid-cols-[1fr_200px_auto]"><label className="text-[10px] text-text-muted">Account email<input required type="email" value={memberEmail} onChange={(event) => setMemberEmail(event.target.value)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><label className="text-[10px] text-text-muted">Project role<select value={memberRole} onChange={(event) => setMemberRole(event.target.value as ProjectRole)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-2 text-xs text-text-primary">{ROLES.map((role) => <option key={role} value={role}>{role.replace('_', ' ')}</option>)}</select></label><button disabled={busy} className="self-end rounded border border-border px-3 py-2 text-xs text-text-primary hover:bg-bg-elevated disabled:opacity-50">Grant access</button></form></section>}
    {canManageUsers && activeProject && <section className="rounded-lg border border-border bg-bg-card p-4"><h2 className="text-sm font-semibold text-text-primary">Create an account and add to {activeProject.name}</h2><p className="mt-1 text-[10px] text-text-muted">The initial password is delivered by your administrator outside BugLens; the user can sign in with it.</p><form onSubmit={submitNewUser} className="mt-3 grid gap-3 sm:grid-cols-2"><label className="text-[10px] text-text-muted">Display name<input required maxLength={120} value={newUserName} onChange={(event) => setNewUserName(event.target.value)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><label className="text-[10px] text-text-muted">Work email<input required type="email" value={newUserEmail} onChange={(event) => setNewUserEmail(event.target.value)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><label className="text-[10px] text-text-muted">Temporary password<input required type="password" minLength={12} value={newUserPassword} onChange={(event) => setNewUserPassword(event.target.value)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-3 text-xs text-text-primary" /></label><label className="text-[10px] text-text-muted">Project role<select value={newUserRole} onChange={(event) => setNewUserRole(event.target.value as ProjectRole)} className="mt-1 block h-9 w-full rounded border border-border bg-bg-base px-2 text-xs text-text-primary">{ROLES.map((role) => <option key={role} value={role}>{role.replace('_', ' ')}</option>)}</select></label><button disabled={busy} className="rounded bg-[#2463eb] px-3 py-2 text-xs font-semibold text-white disabled:opacity-50 sm:col-span-2">Create account and grant access</button></form></section>}
    {!canManageMembers && <p className="rounded-md border border-border bg-bg-card px-4 py-3 text-xs text-text-muted">Your project role is read-only for membership changes.</p>}
  </div>;
}
