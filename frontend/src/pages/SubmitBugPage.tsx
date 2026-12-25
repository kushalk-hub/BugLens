import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bug, FileText, AlertCircle, GitCommit, Link, Key, ChevronDown, Sparkles } from 'lucide-react';
import { createInvestigation, rememberInvestigation } from '@/services/investigations';
import { ApiError } from '@/services/apiClient';
import { ErrorBanner } from '@/components/ErrorBanner';
import { Spinner } from '@/components/Spinner';
import { LButton } from '@/components/light/LButton';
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

const inputClass = (error?: string) =>
  cn(
    'w-full border-2 bg-[#f5f0e8] px-3 py-2 font-mono text-sm text-black placeholder:text-[#777] transition-all focus:outline-none',
    error ? 'border-[#e63b2e] focus:shadow-brutal-sm' : 'border-black focus:bg-white focus:shadow-brutal-sm'
  );

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  icon?: React.ReactNode;
  optional?: boolean;
  hint?: string;
}

function Input({ label, error, icon, optional, hint, id, className, ...props }: InputProps) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        {icon && <span className="text-[#555]">{icon}</span>}
        <label htmlFor={id} className="font-headline text-xs font-bold uppercase tracking-wider text-black">
          {label}
          {optional && <span className="ml-1 font-mono text-[10px] font-normal normal-case text-[#666]">(optional)</span>}
        </label>
      </div>
      <input id={id} className={cn(inputClass(error), className)} {...props} />
      {hint && !error && <p className="font-mono text-[10px] text-[#666]">{hint}</p>}
      {error && <p className="font-mono text-xs font-bold text-[#e63b2e]">{error}</p>}
    </div>
  );
}

interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  error?: string;
  icon?: React.ReactNode;
  optional?: boolean;
  hint?: string;
}

function Textarea({ label, error, icon, optional, hint, id, className, ...props }: TextareaProps) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        {icon && <span className="text-[#555]">{icon}</span>}
        <label htmlFor={id} className="font-headline text-xs font-bold uppercase tracking-wider text-black">
          {label}
          {optional && <span className="ml-1 font-mono text-[10px] font-normal normal-case text-[#666]">(optional)</span>}
        </label>
      </div>
      <textarea id={id} className={cn(inputClass(error), 'min-h-[80px] resize-y', className)} {...props} />
      {hint && !error && <p className="font-mono text-[10px] text-[#666]">{hint}</p>}
      {error && <p className="font-mono text-xs font-bold text-[#e63b2e]">{error}</p>}
    </div>
  );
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
    <div className="mx-auto w-full max-w-2xl flex-1 p-6 md:p-8">
      {/* Header */}
      <div className="mb-6 border-b-2 border-black pb-4">
        <div className="mb-2 flex items-center gap-2 font-mono text-[11px] font-bold uppercase tracking-wider text-[#0055ff]">
          <Bug className="h-3.5 w-3.5" />
          New Investigation
        </div>
        <h1 className="font-headline text-2xl font-extrabold tracking-tight text-black">
          Submit a Bug Investigation
        </h1>
        <p className="mt-1 font-body text-sm text-[#4a4a4a]">
          Describe the bug and BugLens will investigate it using AI-powered evidence analysis.
        </p>
      </div>

      {/* Sample data button */}
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <LButton variant="white" onClick={loadSample}>
          <Sparkles className="h-3.5 w-3.5" />
          Load sample data
        </LButton>
        <span className="font-body text-xs text-[#555]">
          Developer convenience — fills the form with a demo investigation
        </span>
      </div>

      {apiError && (
        <div className="mb-4">
          <ErrorBanner error={apiError} />
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {/* Core fields */}
        <div className="space-y-4 border-2 border-black bg-white p-4 shadow-brutal">
          <h2 className="flex items-center gap-2 font-headline text-xs font-bold uppercase tracking-wider text-black">
            <Bug className="h-3 w-3 text-[#0055ff]" />
            Bug Details
          </h2>

          <Input
            id="title"
            label="Title"
            placeholder="e.g. Payment total incorrect when coupon and discount combined"
            value={form.title}
            onChange={set('title')}
            error={fieldErrors.title}
            required
            maxLength={200}
          />

          <Textarea
            id="description"
            label="Description"
            placeholder="Describe what's happening, expected vs actual behavior..."
            value={form.description}
            onChange={set('description')}
            error={fieldErrors.description}
            icon={<FileText className="h-3 w-3" />}
            required
            rows={4}
            maxLength={10000}
          />

          <Textarea
            id="repro_steps"
            label="Reproduction Steps"
            placeholder={"1. Go to checkout\n2. Apply coupon...\n3. Observe total"}
            value={form.repro_steps}
            onChange={set('repro_steps')}
            error={fieldErrors.repro_steps}
            optional
            rows={3}
            maxLength={5000}
          />

          <Textarea
            id="stack_trace"
            label="Error Message / Stack Trace"
            placeholder="Paste error message or full stack trace here..."
            value={form.stack_trace}
            onChange={set('stack_trace')}
            error={fieldErrors.stack_trace}
            icon={<AlertCircle className="h-3 w-3" />}
            optional
            rows={4}
            maxLength={20000}
            className="text-xs"
          />
        </div>

        {/* Advanced / optional fields */}
        <div className="overflow-hidden border-2 border-black bg-white shadow-brutal">
          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            aria-expanded={showAdvanced}
            className="flex w-full items-center justify-between px-4 py-3 font-headline text-xs font-bold uppercase tracking-wider text-black transition-colors hover:bg-black/5"
          >
            <span className="flex items-center gap-2">
              <GitCommit className="h-3 w-3 text-[#0055ff]" />
              Repository & Tracking
            </span>
            <ChevronDown className={cn('h-4 w-4 transition-transform', showAdvanced && 'rotate-180')} />
          </button>
          {showAdvanced && (
            <div className="space-y-4 border-t-2 border-black px-4 pb-4 pt-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <Input
                  id="repo_url"
                  label="Repository URL"
                  placeholder="https://github.com/org/repo"
                  value={form.repo_url}
                  onChange={set('repo_url')}
                  error={fieldErrors.repo_url}
                  icon={<Link className="h-3 w-3" />}
                  optional
                  type="url"
                />
                <Input
                  id="commit_sha"
                  label="Commit SHA"
                  placeholder="a1b2c3d"
                  value={form.commit_sha}
                  onChange={set('commit_sha')}
                  error={fieldErrors.commit_sha}
                  icon={<GitCommit className="h-3 w-3" />}
                  optional
                  hint="7–40 hex characters"
                />
              </div>
              <Input
                id="jira_key"
                label="Jira Key"
                placeholder="PAY-108"
                value={form.jira_key}
                onChange={set('jira_key')}
                error={fieldErrors.jira_key}
                icon={<Key className="h-3 w-3" />}
                optional
                hint="Format: PROJECT-123"
              />
            </div>
          )}
        </div>

        {/* Submit */}
        <div className="flex items-center justify-between pt-1">
          <p className="font-body text-xs text-[#555]">
            Investigation will start immediately after submission.
          </p>
          <LButton
            variant="yellow"
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 text-sm"
          >
            {submitting ? (
              <>
                <Spinner size="sm" />
                Submitting...
              </>
            ) : (
              <>
                <Bug className="h-4 w-4" />
                Start Investigation
              </>
            )}
          </LButton>
        </div>
      </form>
    </div>
  );
}
