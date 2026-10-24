import { useCallback } from 'react';
import { usePolling } from './usePolling';
import { getInvestigation } from '@/services/investigations';
import type { InvestigationStatusResponse } from '@/types';
import type { ApiError } from '@/services/apiClient';

export interface UseInvestigationResult {
  data: InvestigationStatusResponse | null;
  error: ApiError | null;
  loading: boolean;
  refresh: () => void;
  pollCount: number;
  stalled: boolean;
}

export function useInvestigation(id: string): UseInvestigationResult {
  const fn = useCallback(() => getInvestigation(id), [id]);

  const poll = usePolling<InvestigationStatusResponse>(fn, {
    intervalMs: 1500,
    enabled: true,
    stopWhen: (d) => d.status !== 'RUNNING' && d.status !== 'PENDING',
  });
  return {
    ...poll,
    pollCount: poll.data ? 0 : 0,
    stalled: false,
  };
}
