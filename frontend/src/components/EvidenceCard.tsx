import { ExternalLink, FileCode } from 'lucide-react';
import type { HistoryMatch } from '@/types';
import { SyntheticTag } from './SyntheticTag';
import { cn } from '@/lib/utils';

const sourceTypeLabel: Record<string, string> = {
  MANUAL: 'Manual',
  JIRA: 'Jira',
  GITHUB_ISSUE: 'GitHub Issue',
  GITHUB_PR: 'GitHub PR',
  CONFLUENCE: 'Confluence',
  RCA: 'RCA',
};

interface EvidenceCardProps {
  match: HistoryMatch;
  className?: string;
}

function ScoreBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color = score >= 0.8 ? 'bg-accent-green' : score >= 0.6 ? 'bg-amber-400' : 'bg-text-muted';
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1 rounded-full bg-border overflow-hidden">
        <div className={cn('h-full rounded-full transition-all', color)} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs font-mono text-text-secondary w-8 text-right">{pct}%</span>
    </div>
  );
}

export function EvidenceCard({ match, className }: EvidenceCardProps) {
  return (
    <article
      className={cn(
        'rounded-lg border border-border bg-bg-card p-4 flex flex-col gap-3 hover:border-border-bright/30 transition-colors',
        className
      )}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-col gap-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[10px] uppercase tracking-widest font-semibold text-text-muted bg-bg-elevated px-2 py-0.5 rounded border border-border">
              {sourceTypeLabel[match.source_type] ?? match.source_type}
            </span>
            <SyntheticTag synthetic={match.synthetic} />
          </div>
          <h3 className="text-sm font-medium text-text-primary leading-snug truncate">
            {match.title}
          </h3>
        </div>
        {match.source_url && (
          <a
            href={match.source_url.startsWith('http') ? match.source_url : '#'}
            target="_blank"
            rel="noopener noreferrer"
            className="shrink-0 text-text-muted hover:text-accent-green transition-colors"
            title="Open source"
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        )}
      </div>

      {/* Score */}
      <div>
        <div className="flex items-center justify-between text-xs text-text-muted mb-1">
          <span>Similarity score</span>
        </div>
        <ScoreBar score={match.score} />
      </div>

      {/* Snippet */}
      <p className="text-xs text-text-secondary leading-relaxed line-clamp-3">{match.snippet}</p>

      {/* Affected files */}
      {match.affected_files.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {match.affected_files.map((f) => (
            <span key={f} className="flex items-center gap-1 text-[10px] font-mono text-text-secondary bg-bg-elevated border border-border rounded px-2 py-0.5">
              <FileCode className="w-3 h-3 text-text-muted" />
              {f}
            </span>
          ))}
        </div>
      )}
    </article>
  );
}
