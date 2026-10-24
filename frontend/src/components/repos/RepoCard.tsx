import { MaterialIcon } from '@/components/light/MaterialIcon';
import type { RepoEntry } from '@/services/repoStore';

/**
 * Stitch repo card (code.html:235-297) in the light system.
 * Strict contract: ONLY localStorage fields. No status pills, file counts,
 * sync times, SHAs, progress, or queue data — none exist in any backend response.
 */
export function RepoCard({ repo }: { repo: RepoEntry }) {
  return (
    <article className="flex flex-col justify-between border-2 border-black bg-white shadow-brutal transition-all hover:shadow-brutal-lg">
      <div className="flex flex-col gap-3 border-b-2 border-black p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex min-w-0 items-start gap-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center border-2 border-black bg-[#f5f0e8]">
              <MaterialIcon name="folder" className="text-[20px] text-black" />
            </div>
            <div className="min-w-0">
              <h3 className="truncate font-headline text-lg font-bold tracking-tight text-black">
                {repo.name}
              </h3>
              <span className="block truncate font-mono text-xs text-[#555]" title={repo.path}>
                {repo.path}
              </span>
            </div>
          </div>
          {repo.synthetic && (
            <span className="shrink-0 border border-black bg-[#ffcc00] px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase text-black">
              Synthetic
            </span>
          )}
        </div>
        <div className="flex items-center justify-between border-t border-black/10 pt-1 font-mono text-xs">
          <span className="flex items-center gap-1.5 font-bold text-black">
            <MaterialIcon name="account_tree" className="text-[16px]" />
            <span>{repo.language}</span>
          </span>
          <span className="border border-black bg-[#f5f0e8] px-2 py-0.5 font-semibold text-black">
            Local entry
          </span>
        </div>
      </div>

      <div className="flex flex-col gap-3 p-5">
        <div className="flex items-center gap-3 font-mono text-xs">
          <span className="font-bold text-black">Added {new Date(repo.createdAt).toLocaleDateString()}</span>
          <span className="text-black/40">·</span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full border border-black bg-[#10b981]" />
            <span className="font-semibold text-black">Catalogue only</span>
          </span>
        </div>
        {repo.description && (
          <p className="font-body text-xs leading-relaxed text-[#4a4a4a]">{repo.description}</p>
        )}
      </div>

      <div className="flex items-center gap-2 border-t-2 border-black bg-[#f5f0e8] p-3.5">
        <MaterialIcon name="info" className="shrink-0 text-[16px] text-[#555]" />
        <p className="font-body text-xs leading-snug text-[#4a4a4a]">
          Catalogue only — paths are never sent to the backend. Investigations read the
          server-side sample repo directly.
        </p>
      </div>
    </article>
  );
}
