import { cn } from '@/lib/utils';
import type { StageId, StageState } from '@/services/stageMapping';
import type { StepStatus } from '@/types';

export interface StageProcessViewProps {
  stages: StageState[];
  selected: StageId | null;
  onSelect: (id: StageId) => void;
}

const STATUS_DOT: Record<StepStatus, string> = {
  DONE: 'bg-[#10b981]',
  RUNNING: 'bg-[#ffcc00]',
  FAILED: 'bg-[#e63b2e]',
  SKIPPED: 'bg-[#94a3b8]',
  PENDING: 'bg-[#d0cbc3]',
};

export function StageProcessView({ stages, selected, onSelect }: StageProcessViewProps) {
  return (
    <div className="flex flex-col">
      {stages.map((stage, index) => {
        const isActive = stage.status === 'RUNNING';
        const isLast = index === stages.length - 1;
        return (
          <div key={stage.id} className="flex flex-col">
            <button
              type="button"
              onClick={() => onSelect(stage.id)}
              className={cn(
                'flex items-start gap-3 border-2 border-black bg-white p-3 text-left shadow-brutal-sm transition-all',
                selected === stage.id ? 'bg-[#f5f0e8]' : 'hover:bg-[#faf9f5]',
                isActive ? 'ring-2 ring-[#ffcc00]' : '',
              )}
            >
              <div className="flex h-7 w-7 shrink-0 items-center justify-center border-2 border-black bg-black font-mono text-xs font-bold text-white">
                {String(index + 1).padStart(2, '0')}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-headline text-sm font-bold text-black">{stage.label}</span>
                  <span className={cn('h-2.5 w-2.5 shrink-0 rounded-full border border-black', STATUS_DOT[stage.status])} />
                </div>
                <p className="mt-0.5 truncate font-mono text-[11px] text-[#555]">
                  {stage.detail ?? 'No details available yet.'}
                </p>
                {isActive && (
                  <div className="mt-2 h-1.5 overflow-hidden border border-black bg-[#f5f0e8]" aria-busy="true">
                    <div className="h-full w-1/3 animate-pulse bg-[#ffcc00]" />
                  </div>
                )}
              </div>
            </button>
            {!isLast && (
              <div className="flex justify-center py-1">
                <div className={cn('h-4 w-0.5', stage.status === 'DONE' ? 'bg-[#10b981]' : 'bg-[#d0cbc3]')} />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
