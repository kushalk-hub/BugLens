import { useEffect, useMemo, useState } from 'react';
import { BookOpen, FileText, RefreshCw, Send, Sparkles } from 'lucide-react';
import { EmptyState, ErrorPanel, LoadingPanel, PageHeader } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { MaterialIcon } from '@/components/light/MaterialIcon';
import { useAuth } from '@/contexts/AuthContext';
import { ApiError } from '@/services/apiClient';
import { getRecentInvestigations, type RecentInvestigation } from '@/services/investigations';
import {
  generateDocumentation,
  listDocumentation,
  publishDocumentation,
  unpublishDocumentation,
} from '@/services/platform';
import { cn } from '@/lib/utils';
import type { DocumentationPage } from '@/types';

function errorText(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return err instanceof Error ? err.message : fallback;
}

export function DeveloperConfluencePage() {
  const { activeProject } = useAuth();
  const [docs, setDocs] = useState<DocumentationPage[]>([]);
  const [investigations, setInvestigations] = useState<RecentInvestigation[]>([]);
  const [selectedDocId, setSelectedDocId] = useState('');
  const [investigationId, setInvestigationId] = useState('');
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const selectedDoc = useMemo(
    () => docs.find((doc) => doc.id === selectedDocId) ?? docs[0] ?? null,
    [docs, selectedDocId]
  );
  const terminal = investigations.filter(
    (item) => item.status === 'COMPLETED' || item.status === 'NEEDS_REVIEW' || item.status === 'FAILED'
  );

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [pages, items] = await Promise.all([
        listDocumentation(activeProject?.id),
        getRecentInvestigations(activeProject?.id),
      ]);
      setDocs(pages);
      setInvestigations(items);
      if (!selectedDocId && pages[0]) setSelectedDocId(pages[0].id);
      if (!investigationId && items[0]) setInvestigationId(items[0].id);
    } catch (err) {
      setError(errorText(err, 'Documentation could not be loaded.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeProject) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeProject?.id]);

  const generate = async () => {
    if (!investigationId) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const page = await generateDocumentation({
        project_id: activeProject?.id,
        investigation_id: investigationId,
        title: title.trim() || undefined,
      });
      const pages = await listDocumentation(activeProject?.id);
      setDocs(pages);
      setSelectedDocId(page.id);
      setTitle('');
      setNotice('Draft generated from the persisted investigation evidence.');
    } catch (err) {
      setError(errorText(err, 'Documentation generation failed.'));
    } finally {
      setBusy(false);
    }
  };

  const togglePublish = async () => {
    if (!selectedDoc) return;
    setBusy(true);
    setError('');
    try {
      const updated =
        selectedDoc.status === 'PUBLISHED'
          ? await unpublishDocumentation(selectedDoc.id)
          : await publishDocumentation(selectedDoc.id);
      setDocs((current) => current.map((doc) => (doc.id === updated.id ? updated : doc)));
      setNotice(
        updated.status === 'PUBLISHED'
          ? 'Published to the internal Developer Confluence. External Confluence sync is not configured.'
          : 'Returned to draft.'
      );
    } catch (err) {
      setError(errorText(err, 'Could not update the page status.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-7xl flex-1 p-6 md:p-8">
      <PageHeader
        title="Developer Confluence"
        eyebrow="BugLens / Knowledge"
        actions={
          <LButton variant="white" onClick={() => void load()} disabled={loading || busy}>
            <RefreshCw className={cn('h-3.5 w-3.5', loading && 'animate-spin')} /> Refresh
          </LButton>
        }
      />

      <p className="mt-3 font-body text-sm text-[#4a4a4a]">
        Generate reviewable documentation from real investigation evidence. Pages are stored in
        BugLens; publishing marks them available internally, not in an external Atlassian site.
      </p>

      {error && (
        <div className="mt-4">
          <ErrorPanel code="DOCUMENTATION_ERROR" message={error} onRetry={() => void load()} />
        </div>
      )}
      {notice && (
        <div className="mt-4 border-2 border-black bg-[#d1fae5] px-3 py-2 font-mono text-xs font-bold text-black shadow-brutal-sm">
          {notice}
        </div>
      )}

      <section className="mt-5 grid gap-3 border-2 border-black bg-white p-4 shadow-brutal md:grid-cols-[1fr_1fr_auto]">
        <label className="flex flex-col gap-1">
          <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-black">
            Investigation
          </span>
          <select
            value={investigationId}
            onChange={(event) => setInvestigationId(event.target.value)}
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          >
            <option value="">Select a terminal investigation</option>
            {terminal.map((item) => (
              <option key={item.id} value={item.id}>
                {item.title} · {item.status}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1">
          <span className="font-mono text-[11px] font-bold uppercase tracking-wider text-black">
            Page title (optional)
          </span>
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Use the bug title"
            className="h-9 border-2 border-black bg-white px-2 font-body text-sm text-black focus:outline-none"
          />
        </label>
        <div className="flex items-end">
          <LButton variant="yellow" onClick={() => void generate()} disabled={busy || !investigationId}>
            <Sparkles className="h-3.5 w-3.5" /> {busy ? 'Working…' : 'Generate draft'}
          </LButton>
        </div>
      </section>

      {loading ? (
        <div className="mt-6">
          <LoadingPanel message="Loading documentation…" />
        </div>
      ) : docs.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            icon="book"
            title="No documentation yet"
            body="Pick a completed investigation and generate a draft from its persisted evidence."
          />
        </div>
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-[320px_1fr]">
          <aside className="flex flex-col gap-2">
            {docs.map((doc) => (
              <button
                key={doc.id}
                type="button"
                onClick={() => setSelectedDocId(doc.id)}
                className={cn(
                  'border-2 p-3 text-left shadow-brutal-sm transition',
                  selectedDoc?.id === doc.id
                    ? 'border-black bg-[#ffcc00]'
                    : 'border-black bg-white hover:bg-[#f5f0e8]'
                )}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-headline text-sm font-bold text-black">{doc.title}</span>
                  <span
                    className={cn(
                      'border border-black px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase',
                      doc.status === 'PUBLISHED' ? 'bg-[#10b981] text-black' : 'bg-white text-black'
                    )}
                  >
                    {doc.status}
                  </span>
                </div>
                <p className="mt-1 font-mono text-[10px] text-[#555]">{doc.slug}</p>
              </button>
            ))}
          </aside>

          {selectedDoc && (
            <article className="border-2 border-black bg-white p-5 shadow-brutal">
              <header className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-black pb-3">
                <div className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-black" />
                  <h2 className="font-headline text-lg font-bold text-black">{selectedDoc.title}</h2>
                </div>
                <LButton
                  variant={selectedDoc.status === 'PUBLISHED' ? 'white' : 'black'}
                  onClick={() => void togglePublish()}
                  disabled={busy}
                >
                  {selectedDoc.status === 'PUBLISHED' ? (
                    <>
                      <FileText className="h-3.5 w-3.5" /> Unpublish
                    </>
                  ) : (
                    <>
                      <Send className="h-3.5 w-3.5" /> Publish internally
                    </>
                  )}
                </LButton>
              </header>
              <div className="mt-3 flex flex-wrap items-center gap-3 font-mono text-[10px] text-[#555]">
                <span className="inline-flex items-center gap-1">
                  <MaterialIcon name="history" className="text-[13px]" /> {selectedDoc.status}
                </span>
                <span>investigation {selectedDoc.investigation_id?.slice(0, 8) ?? 'manual'}</span>
                <span>updated {new Date(selectedDoc.updated_at).toLocaleString()}</span>
              </div>
              <pre className="mt-4 max-h-[65vh] overflow-auto whitespace-pre-wrap border-2 border-black bg-[#faf7f2] p-4 font-mono text-xs leading-relaxed text-black">
                {selectedDoc.body_markdown}
              </pre>
            </article>
          )}
        </div>
      )}
    </div>
  );
}
