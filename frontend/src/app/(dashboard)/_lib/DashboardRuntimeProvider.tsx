'use client';

import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, type ReactNode } from 'react';
import { queryKeys } from './api/queries';
import type { GenerationStatus } from './types';
import {
  ACTIVE_GENERATION_STATUSES,
  TERMINAL_GENERATION_STATUSES,
} from './generations';
import { useGenerationStatuses } from './selectors';

/**
 * Lightweight watcher: when a generation moves from active to a terminal
 * status through polling, dependent resources are refreshed.
 */
export function DashboardRuntimeProvider({
  children,
}: {
  readonly children: ReactNode;
}) {
  const queryClient = useQueryClient();
  const statuses = useGenerationStatuses();
  const previousRef = useRef<Map<string, GenerationStatus> | null>(null);

  useEffect(() => {
    const current = new Map(statuses.map((entry) => [entry.id, entry.status]));
    const previous = previousRef.current;
    previousRef.current = current;
    if (!previous) return;
    const completed = statuses.some((entry) => {
      const before = previous.get(entry.id);
      return (
        before !== undefined &&
        ACTIVE_GENERATION_STATUSES.has(before) &&
        TERMINAL_GENERATION_STATUSES.has(entry.status)
      );
    });
    if (!completed) return;
    void queryClient.invalidateQueries({ queryKey: queryKeys.characters });
    void queryClient.invalidateQueries({ queryKey: queryKeys.animations });
    void queryClient.invalidateQueries({ queryKey: queryKeys.triggers });
    void queryClient.invalidateQueries({ queryKey: queryKeys.wallet });
    void queryClient.invalidateQueries({ queryKey: queryKeys.transactions });
  }, [queryClient, statuses]);

  return <>{children}</>;
}
