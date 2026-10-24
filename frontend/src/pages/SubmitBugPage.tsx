import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bug, FileText, AlertCircle, GitCommit, Link, Key, ChevronDown, Sparkles } from 'lucide-react';
import { createInvestigation } from '@/services/investigations';
import { rememberInvestigation } from '@/services/investigations';
import { ApiError } from '@/services/apiClient';
import { ErrorBanner } from '@/components/ErrorBanner';
import { Spinner } from '@/components/Spinner';
import { cn } from '@/lib/utils';
import { useAuth } from '@/contexts/AuthContext';
import type { Severity } from '@/types';

interface FormData {
  title: string;
  description: string;
  repro_steps: string;
  stack_trace: string;
  jira_key: string;
  repo_url: string;
  commit_sha: string;
  severity: '' | Severity;
  expected_behavior: string;
  actual_behavior: string;
  affected_service: string;
  environment: string;
  time_range_start: string;
  time_range_end: string;
}

interface FieldErrors {
  title?: string;
  description?: string;
  repro_steps?: string;
  stack_trace?: string;
  jira_key?: string;
  repo_url?: string;
  commit_sha?: string;
  severity?: string;
  expected_behavior?: string;
  actual_behavior?: string;
  affected_service?: string;
  environment?: string;
  time_range_start?: string;
  time_range_end?: string;
}

const SAMPLE_DATA: FormData = {
  title: 'Child blueprint route drops the parent URL prefix',
  description:
    'Registering a child blueprint under a parent with url_prefix="/shop" leaves the child route at /items. The child route should inherit the parent prefix and resolve to /shop/items.',
  repro_steps:
    '1. Create a parent Blueprint with url_prefix="/shop".\n2. Register a child Blueprint that defines route "/items".\n3. Register the parent on an App.\n4. Resolve the child route; it incorrectly returns /items instead of /shop/items.',
  stack_trace:
    'AssertionError: Expected /shop/items, got /items\nTarget regression: tests/test_blueprints.py::TestNestedBlueprintPrefix',
  jira_key: '',
  repo_url: '',
  commit_sha: '0f829330d60e89d4a97c3509114936ddda6db63b',
  severity: 'HIGH',
  expected_behavior: 'The child route resolves to /shop/items and inherits the parent prefix.',
  actual_behavior: 'The child route resolves to /items, dropping the parent prefix.',
  affected_service: 'tinyroute.blueprints',
  environment: 'local / docker-compose',
  time_range_start: '',
  time_range_end: '',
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
  if (data.expected_behavior.length > 5000) errors.expected_behavior = 'Expected behavior must be ≤ 5000 characters';
  if (data.actual_behavior.length > 5000) errors.actual_behavior = 'Actual behavior must be ≤ 5000 characters';
  if (data.affected_service.length > 200) errors.affected_service = 'Service must be ≤ 200 characters';
  if (data.environment.length > 200) errors.environment = 'Environment must be ≤ 200 characters';
  if (data.time_range_start && data.time_range_end && data.time_range_start > data.time_range_end)
    errors.time_range_end = 'End must be after start';
  return errors;
}

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  icon?: React.ReactNode;
  optional?: boolean;
  hint?: string;
}

function Input({ label, error, icon, optional, hint, className, ...props }: InputProps) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        {icon && <span className="text-text-muted">{icon}</span>}
        <label className="text-xs font-medium text-text-secondary">
          {label}
          {optional && <span className="ml-1 text-text-muted font-normal">(optional)</span>}
        </label>
      </div>
      <input
        className={cn(
          'w-full h-9 rounded-md border bg-bg-base px-3 text-sm text-text-primary placeholder:text-text-muted',
          'focus:outline-none focus:ring-1 transition-colors',
          error
            ? 'border-red-700/60 focus:border-red-600 focus:ring-red-900/30'
            : 'border-border focus:border-accent-green/50 focus:ring-accent-green/20',
          className
        )}
        {...props}
      />
      {hint && !error && <p className="text-[10px] text-text-muted">{hint}</p>}
      {error && <p className="text-[10px] text-red-400">{error}</p>}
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

function Textarea({ label, error, icon, optional, hint, className, ...props }: TextareaProps) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-1.5">
        {icon && <span className="text-text-muted">{icon}</span>}
        <label className="text-xs font-medium text-text-secondary">
          {label}
          {optional && <span className="ml-1 text-text-muted font-normal">(optional)</span>}
        </label>
      </div>
      <textarea
        className={cn(
          'w-full rounded-md border bg-bg-base px-3 py-2 text-sm text-text-primary placeholder:text-text-muted font-mono',
          'focus:outline-none focus:ring-1 transition-colors resize-y min-h-[80px]',
          error
            ? 'border-red-700/60 focus:border-red-600 focus:ring-red-900/30'
            : 'border-border focus:border-accent-green/50 focus:ring-accent-green/20',
          className
        )}
        {...props}
      />
      {hint && !error && <p className="text-[10px] text-text-muted">{hint}</p>}
      {error && <p className="text-[10px] text-red-400">{error}</p>}
    </div>
  );
}

export function SubmitBugPage() {
  const navigate = useNavigate();
  const { activeProject } = useAuth();
  const [form, setForm] = useState<FormData>({
    title: '', description: '', repro_steps: '', stack_trace: '',
    jira_key: '', repo_url: '', commit_sha: '',
    severity: '', expected_behavior: '', actual_behavior: '',
    affected_service: '', environment: '', time_range_start: '', time_range_end: '',
  });
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [apiError, setApiError] = useState<ApiError | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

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
        severity: form.severity || null,
        expected_behavior: form.expected_behavior.trim() || null,
        actual_behavior: form.actual_behavior.trim() || null,
        affected_service: form.affected_service.trim() || null,
        environment: form.environment.trim() || null,
        time_range_start: form.time_range_start
          ? new Date(form.time_range_start).toISOString()
          : null,
        time_range_end: form.time_range_end ? new Date(form.time_range_end).toISOString() : null,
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
    <div className="p-6 max-w-2xl mx-auto animate-fade-in">
      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center gap-2 text-accent-green text-xs font-medium mb-2">
          <Bug className="w-3.5 h-3.5" />
          New Investigation
        </div>
        <h1 className="text-xl font-bold text-text-primary">Submit a Bug Investigation</h1>
        <p className="text-sm text-text-secondary mt-1">
          Describe the bug and BugLens will investigate it using AI-powered evidence analysis.
        </p>
      </div>

      {/* Sample data button */}
      <div className="mb-4 flex items-center gap-3">
        <button
          type="button"
          onClick={loadSample}
          className="flex items-center gap-1.5 text-xs text-accent-green border border-accent-green/30 bg-accent-green/8 hover:bg-accent-green/15 px-3 py-1.5 rounded-md transition-colors"
        >
          <Sparkles className="w-3.5 h-3.5" />
          Load BL-001 fixture
        </button>
        <span className="text-xs text-text-muted">Reproducible bundled bug at a pinned baseline revision</span>
      </div>

      {apiError && (
        <ErrorBanner error={apiError} className="mb-4" />
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {/* Core fields */}
        <div className="rounded-lg border border-border bg-bg-card p-4 space-y-4">
          <h2 className="text-xs font-semibold text-text-secondary uppercase tracking-wider flex items-center gap-2">
            <Bug className="w-3 h-3 text-accent-green" />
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
            icon={<FileText className="w-3 h-3" />}
            required
            rows={4}
            maxLength={10000}
          />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Textarea
              id="expected_behavior"
              label="Expected behavior"
              placeholder="What should happen?"
              value={form.expected_behavior}
              onChange={set('expected_behavior')}
              error={fieldErrors.expected_behavior}
              optional
              rows={3}
              maxLength={5000}
            />
            <Textarea
              id="actual_behavior"
              label="Actual behavior"
              placeholder="What happens instead?"
              value={form.actual_behavior}
              onChange={set('actual_behavior')}
              error={fieldErrors.actual_behavior}
              optional
              rows={3}
              maxLength={5000}
            />
          </div>

          <Textarea
            id="repro_steps"
            label="Reproduction Steps"
            placeholder="1. Go to checkout&#10;2. Apply coupon...&#10;3. Observe total"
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
            icon={<AlertCircle className="w-3 h-3" />}
            optional
            rows={4}
            maxLength={20000}
            className="text-xs"
          />
        </div>

        {/* Advanced / optional fields */}
        <div className="rounded-lg border border-border bg-bg-card overflow-hidden">
          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="w-full flex items-center justify-between px-4 py-3 text-xs font-semibold text-text-secondary uppercase tracking-wider hover:bg-bg-hover transition-colors"
          >
            <span className="flex items-center gap-2">
              <GitCommit className="w-3 h-3 text-accent-green" />
              Repository & Tracking
            </span>
            <ChevronDown className={cn('w-4 h-4 transition-transform', showAdvanced && 'rotate-180')} />
          </button>
          {showAdvanced && (
            <div className="px-4 pb-4 space-y-4 border-t border-border pt-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="flex flex-col gap-1">
                  <label htmlFor="severity" className="text-xs font-medium text-text-secondary">
                    Severity <span className="ml-1 font-normal text-text-muted">(optional)</span>
                  </label>
                  <select
                    id="severity"
                    value={form.severity}
                    onChange={(event) =>
                      setForm((prev) => ({ ...prev, severity: event.target.value as '' | Severity }))
                    }
                    className="h-9 rounded-md border border-border bg-bg-base px-3 text-sm text-text-primary focus:border-accent-green/50 focus:outline-none focus:ring-1 focus:ring-accent-green/20"
                  >
                    <option value="">Not specified</option>
                    <option value="CRITICAL">Critical</option>
                    <option value="HIGH">High</option>
                    <option value="MEDIUM">Medium</option>
                    <option value="LOW">Low</option>
                    <option value="INFO">Info</option>
                  </select>
                </div>
                <Input
                  id="affected_service"
                  label="Affected service or module"
                  placeholder="e.g. billing.invoices"
                  value={form.affected_service}
                  onChange={set('affected_service')}
                  error={fieldErrors.affected_service}
                  optional
                  maxLength={200}
                />
                <Input
                  id="environment"
                  label="Environment"
                  placeholder="e.g. staging / docker / prod"
                  value={form.environment}
                  onChange={set('environment')}
                  error={fieldErrors.environment}
                  optional
                  maxLength={200}
                />
                <div className="grid grid-cols-2 gap-3">
                  <Input
                    id="time_range_start"
                    label="Window start"
                    value={form.time_range_start}
                    onChange={set('time_range_start')}
                    error={fieldErrors.time_range_start}
                    optional
                    type="datetime-local"
                  />
                  <Input
                    id="time_range_end"
                    label="Window end"
                    value={form.time_range_end}
                    onChange={set('time_range_end')}
                    error={fieldErrors.time_range_end}
                    optional
                    type="datetime-local"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  id="repo_url"
                  label="Repository URL"
                  placeholder="https://github.com/org/repo"
                  value={form.repo_url}
                  onChange={set('repo_url')}
                  error={fieldErrors.repo_url}
                  icon={<Link className="w-3 h-3" />}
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
                  icon={<GitCommit className="w-3 h-3" />}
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
                icon={<Key className="w-3 h-3" />}
                optional
                hint="Format: PROJECT-123"
              />
            </div>
          )}
        </div>

        {/* Submit */}
        <div className="flex items-center justify-between pt-1">
          <p className="text-xs text-text-muted">
            Investigation will start immediately after submission.
          </p>
          <button
            type="submit"
            disabled={submitting}
            className={cn(
              'flex items-center gap-2 rounded-lg px-6 py-2.5 text-sm font-semibold transition-all',
              submitting
                ? 'bg-bg-elevated text-text-muted cursor-not-allowed border border-border'
                : 'bg-accent-green text-bg-base hover:bg-accent-green-dim shadow-glow-green-sm hover:shadow-glow-green'
            )}
          >
            {submitting ? (
              <>
                <Spinner size="sm" />
                Submitting...
              </>
            ) : (
              <>
                <Bug className="w-4 h-4" />
                Start Investigation
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
