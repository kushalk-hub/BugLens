import { useCallback, useEffect, useRef, useState } from 'react';
import type { ApiError } from '@/services/apiClient';

export interface UsePollingOptions<T> {
  intervalMs: number;
  enabled?: boolean;
  stopWhen?: (data: T) => boolean;
}

export interface UsePollingResult<T> {
  data: T | null;
  error: ApiError | null;
  loading: boolean;
  refresh: () => void;
}

export function usePolling<T>(
  fn: () => Promise<T>,
  { intervalMs, enabled = true, stopWhen }: UsePollingOptions<T>
): UsePollingResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const isFetchingRef = useRef(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);
  const stoppedRef = useRef(false);

  const clearTimer = () => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  };

  const doFetch = useCallback(async () => {
    if (isFetchingRef.current || !mountedRef.current || stoppedRef.current) return;

    isFetchingRef.current = true;
    try {
      const result = await fn();
      if (!mountedRef.current) return;
      setData(result);
      setError(null);
      if (stopWhen && stopWhen(result)) {
        stoppedRef.current = true;
        return;
      }
      if (enabled && !stoppedRef.current) {
        timerRef.current = setTimeout(doFetch, intervalMs);
      }
    } catch (err) {
      if (!mountedRef.current) return;
      setError(err as ApiError);
      stoppedRef.current = true;
    } finally {
      if (mountedRef.current) {
        isFetchingRef.current = false;
        setLoading(false);
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fn, intervalMs, enabled]);

  const refresh = useCallback(() => {
    clearTimer();
    stoppedRef.current = false;
    setLoading(true);
    doFetch();
  }, [doFetch]);

  useEffect(() => {
    mountedRef.current = true;
    stoppedRef.current = false;
    if (enabled) {
      setLoading(true);
      doFetch();
    }
    return () => {
      mountedRef.current = false;
      clearTimer();
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled]);

  return { data, error, loading, refresh };
}
