import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bug, ChevronDown, FileText, GitCommit, Key, Link as LinkIcon, Sparkles } from 'lucide-react';
import { createInvestigation, rememberInvestigation } from '@/services/investigations';
import { ApiError } from '@/services/apiClient';
import { LButton } from '@/components/light/LButton';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ErrorState,
  Field,
  Input,
  Textarea,
} from '@/components/ui';
import { cn } from '@/lib/utils';
import { useAuth } from '@/contexts/AuthContext';

interface FormData {
  title: string;
  description: string;
  repro_steps: string;
  stack_trace: string;
  jira_key: string;
  repo_url: string;
  commit_sha: string;
}

interface FieldErrors {
  title?: string;
  description?: string;
  repro_steps?: string;
  stack_trace?: string;
  jira_key?: string;
  repo_url?: string;
  commit_sha?: string;
}

const SAMPLE_DATA: FormData = {
  title: 'Payment total incorrect when coupon and discount are combined',
  description:
    'When a user applies both a percentage coupon code (e.g., SAVE20) and an item-level discount at checkout, the final payment total is calculated incorrectly. The coupon appears to be applied before the item discount, resulting in a higher total than expected.',
  repro_steps:
    '1. Add an item with a 10% item-level discount to the cart.\n2. Apply coupon code "SAVE20" (20% off).\n3. Proceed to checkout.\n4. Observe the total — it does not match manual calculation.',
  stack_trace:
    'Traceback (most recent call last):\n  File "shop/checkout.py", line 84, in calculate_total\n    total = apply_coupon(subtotal, coupon)\n  File "shop/pricing.py", line 42, in apply_coupon\n    return subtotal * (1 - coupon.rate)\nAssertionError: Expected 72.00, got 76.80',
  jira_key: 'PAY-108',
  repo_url: 'https://github.com/example/shop',
  commit_sha: 'a1b2c3d',
};

function validateForm(data: FormData): FieldErrors {
  const errors: FieldErrors = {};
  if (!data.title.trim()) errors.title = 'Title is required';
  else if (data.title.length > 200) errors.title = 'Title must be ≤ 200 characters';
  if (!data.description.trim()) errors.description = 'Description is required';
  else if (data.description.length > 10000) errors.description = 'Description must be ≤ 10000 characters';
  if (data.repro_steps.length > 5000) errors.repro_steps = 'Repro steps must be ≤ 5000 characters';
  if (data.stack_trace.length > 20000) errors.stack_trace = 'Stack trace must be ≤ 20000 characters';
  if (data.jira_key && !/^[A-Z][A-Z0-9]+-\d+$/.test(data.jira_key))
    errors.jira_key = 'Jira key must match pattern, e.g. PAY-108';
  if (data.repo_url && !/^https?:\/\//.test(data.repo_url))
    errors.repo_url = 'Repo URL must start with http:// or https://';
  if (data.commit_sha && !/^[0-9a-fA-F]{7,40}$/.test(data.commit_sha))
    errors.commit_sha = 'Commit SHA must be 7–40 hex characters';
  return errors;
}

function LabelIcon({ children }: { children: React.ReactNode }) {
  return <span className="mr-1 align-text-bottom text-ink-muted" aria-hidden>{children}</span>;
}

export function SubmitBugPage() {
  const navigate = useNavigate();
  const { activeProject } = useAuth();
  const [form, setForm] = useState<FormData>({
    title: '', description: '', repro_steps: '', stack_trace: '',
    jira_key: '', repo_url: '', commit_sha: '',
  });
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [apiError, setApiError] = useState<ApiError | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(true);

  const set = (key: keyof FormData) => (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>
  ) => {
    setForm((prev) => ({ ...prev, [key]: e.target.value }));
    if (fieldErrors[key]) setFieldErrors((prev) => ({ ...prev, [key]: undefined }));
  };

  const loadSample = () => {
    setForm(SAMPLE_DATA);
    setFieldErrors({});
    setApiError(null);
    setShowAdvanced(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const errors = validateForm(form);
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }
    setSubmitting(true);
    setApiError(null);
    try {
      const summary = await createInvestigation({
        project_id: activeProject?.id,
        title: form.title.trim(),
        description: form.description.trim(),
        repro_steps: form.repro_steps.trim() || null,
        stack_trace: form.stack_trace.trim() || null,
        source: 'MANUAL',
        jira_key: form.jira_key.trim() || null,
        repo_url: form.repo_url.trim() || null,
        commit_sha: form.commit_sha.trim() || null,
      });
      rememberInvestigation(summary, form.title.trim());
      navigate(`/investigations/${summary.id}`);
    } catch (err) {
      setApiError(err as ApiError);
      if (err instanceof ApiError && err.code === 'VALIDATION_ERROR') {
        const fe: FieldErrors = {};
        err.details.forEach((d) => {
          if (d.field) fe[d.field as keyof FieldErrors] = d.issue;
        });
        setFieldErrors(fe);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-3xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
      <header className="border-b border-border-subtle pb-5">
        <p className="bl-label flex items-center gap-1.5"><Bug className="h-3.5 w-3.5" aria-hidden /> New Investigation</p>
        <h1 className="mt-1.5 font-headline text-2xl font-extrabold tracking-tight text-ink">
          Submit a Bug Investigation
        </h1>
        <p className="mt-1.5 max-w-2xl text-sm text-ink-muted">
          Describe the bug and BugLens will investigate it using historical evidence, code analysis and local GPT-2.
        </p>
        {activeProject && (
          <p className="mt-3 inline-flex items-center gap-2 border border-border-subtle bg-white px-2.5 py-1 font-mono text-[11px] text-ink-secondary">
            <span className="bl-label">Workspace</span> {activeProject.name}
          </p>
        )}
      </header>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <LButton variant="white" onClick={loadSample}>
          <Sparkles className="h-3.5 w-3.5" aria-hidden />
          Load sample data
        </LButton>
        <span className="text-xs text-ink-muted">Developer convenience — fills the form with a demo investigation.</span>
      </div>

      {apiError && (
        <div className="mt-4">
          <ErrorState code={apiError.code} message={apiError.message} details={apiError.details} />
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
        <Card>
          <CardHeader className="bg-bg-elevated/40">
            <CardTitle title="Bug Details" subtitle="Required fields start the investigation." />
          </CardHeader>
          <CardContent className="space-y-4">
            <Field label={<><LabelIcon><Bug className="h-3.5 w-3.5" /></LabelIcon>Title</>} error={fieldErrors.title} htmlFor="title" required>
              {(id, describedBy) => (
                <Input
                  id={id}
                  aria-describedby={describedBy}
                  aria-invalid={Boolean(fieldErrors.title) || undefined}
                  placeholder="e.g. Payment total incorrect when coupon and discount combined"
                  value={form.title}
                  onChange={set('title')}
                  maxLength={200}
                />
              )}
            </Field>

            <Field label={<><LabelIcon><FileText className="h-3.5 w-3.5" /></LabelIcon>Description</>} error={fieldErrors.description} htmlFor="description" required>
              {(id, describedBy) => (
                <Textarea
                  id={id}
                  aria-describedby={describedBy}
                  aria-invalid={Boolean(fieldErrors.description) || undefined}
                  placeholder="Describe what's happening, expected vs actual behavior..."
                  value={form.description}
                  onChange={set('description')}
                  rows={5}
                  maxLength={10000}
                />
              )}
            </Field>

            <Field label="Reproduction Steps" error={fieldErrors.repro_steps} htmlFor="repro_steps" hint="Optional — steps to reproduce the failure.">
              {(id, describedBy) => (
                <Textarea
                  id={id}
                  aria-describedby={describedBy}
                  placeholder={"1. Go to checkout\n2. Apply coupon...\n3. Observe total"}
                  value={form.repro_steps}
                  onChange={set('repro_steps')}
                  rows={3}
                  maxLength={5000}
                />
              )}
            </Field>

            <Field label={<><LabelIcon><FileText className="h-3.5 w-3.5" /></LabelIcon>Error Message / Stack Trace</>} error={fieldErrors.stack_trace} htmlFor="stack_trace" hint="Optional — paste the error message or full stack trace.">
              {(id, describedBy) => (
                <Textarea
                  id={id}
                  aria-describedby={describedBy}
                  placeholder="Paste error message or full stack trace here..."
                  value={form.stack_trace}
                  onChange={set('stack_trace')}
                  rows={5}
                  maxLength={20000}
                  className="text-[11px]"
                />
              )}
            </Field>
          </CardContent>
        </Card>

        <Card>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            aria-expanded={showAdvanced}
            aria-controls="advanced-fields"
            className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-bg-elevated/60 sm:px-5"
          >
            <span className="flex items-center gap-2 font-headline text-xs font-bold uppercase tracking-wider text-ink">
              <GitCommit className="h-3.5 w-3.5 text-accent-green" aria-hidden />
              Repository & Tracking
              <span className="font-mono text-[10px] font-normal normal-case text-ink-muted">(optional)</span>
            </span>
            <ChevronDown className={cn('h-4 w-4 text-ink-muted transition-transform', showAdvanced && 'rotate-180')} aria-hidden />
          </button>
          {showAdvanced && (
            <CardContent id="advanced-fields" className="space-y-4 border-t border-border-subtle">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <Field label={<><LabelIcon><LinkIcon className="h-3.5 w-3.5" /></LabelIcon>Repository URL</>} error={fieldErrors.repo_url} htmlFor="repo_url" hint="http:// or https://">
                  {(id, describedBy) => (
                    <Input
                      id={id}
                      aria-describedby={describedBy}
                      type="url"
                      placeholder="https://github.com/org/repo"
                      value={form.repo_url}
                      onChange={set('repo_url')}
                    />
                  )}
                </Field>
                <Field label={<><LabelIcon><GitCommit className="h-3.5 w-3.5" /></LabelIcon>Commit SHA</>} error={fieldErrors.commit_sha} htmlFor="commit_sha" hint="7–40 hex characters">
                  {(id, describedBy) => (
                    <Input
                      id={id}
                      aria-describedby={describedBy}
                      placeholder="a1b2c3d"
                      value={form.commit_sha}
                      onChange={set('commit_sha')}
                    />
                  )}
                </Field>
              </div>
              <Field label={<><LabelIcon><Key className="h-3.5 w-3.5" /></LabelIcon>Jira Key</>} error={fieldErrors.jira_key} htmlFor="jira_key" hint="Format: PROJECT-123">
                {(id, describedBy) => (
                  <Input
                    id={id}
                    aria-describedby={describedBy}
                    placeholder="PAY-108"
                    value={form.jira_key}
                    onChange={set('jira_key')}
                    className="sm:max-w-xs"
                  />
                )}
              </Field>
            </CardContent>
          )}
        </Card>

        <div className="flex flex-col-reverse items-stretch justify-between gap-3 border-t border-border-subtle pt-4 sm:flex-row sm:items-center">
          <p className="text-xs text-ink-muted">Investigation starts immediately after submission. Human review remains mandatory before any PR.</p>
          <LButton
            variant="yellow"
            type="submit"
            disabled={submitting}
            loading={submitting}
            className="shrink-0 px-6 py-2.5 text-sm"
          >
            {submitting ? 'Submitting…' : <><Bug className="h-4 w-4" aria-hidden /> Start Investigation</>}
          </LButton>
        </div>
      </form>
    </div>
  );
}
