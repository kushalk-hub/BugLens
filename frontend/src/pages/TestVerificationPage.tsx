import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, FlaskConical, Info } from 'lucide-react';

export function TestVerificationPage() {
  return <div className="mx-auto max-w-4xl space-y-5 p-5 md:p-7">
    <div><div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-[.18em] text-accent-green"><FlaskConical className="h-3.5 w-3.5"/>Verification</div><h1 className="text-2xl font-semibold text-text-primary">Test verification</h1><p className="mt-1 text-xs text-text-muted">Execution evidence is reported per investigation.</p></div>
    <div className="rounded-lg border border-amber-800/40 bg-amber-950/15 p-4"><div className="flex items-start gap-3"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400"/><div><h2 className="text-sm font-medium text-text-primary">No test execution feed is available</h2><p className="mt-1 text-xs leading-relaxed text-text-muted">The API does not expose a standalone test-run endpoint. The investigation report contract includes the actual outcome, command, counts, duration, and captured output when a test run exists.</p></div></div></div>
    <div className="rounded-lg border border-border bg-bg-card p-4"><div className="flex items-start gap-2"><Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-green"/><div><h2 className="text-xs font-medium text-text-primary">Verification is evidence based</h2><p className="mt-1 text-[11px] leading-relaxed text-text-muted">A passing test alone does not establish that a defect is fixed. BugLens keeps test outcomes separate from the deterministic verification status and lists limitations or unresolved questions in each report.</p><Link to="/investigations" className="mt-3 inline-flex items-center gap-1 text-[11px] text-accent-green hover:underline">Open an investigation report<ArrowRight className="h-3 w-3"/></Link></div></div></div>
  </div>;
}
