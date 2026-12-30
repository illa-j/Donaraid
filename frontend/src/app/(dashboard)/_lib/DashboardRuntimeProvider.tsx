'use client';

import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, type ReactNode } from 'react';
import { animationDtoSchema, characterDtoSchema } from './api/schemas';
import { queryKeys } from './api/queries';
import { apiPost, toApiErrorMessage } from '@/shared/api/client';
import {
  advanceDemoGenerations,
  completeDemoGeneration,
  failDemoGeneration,
  getDemoGenerationsSnapshot,
} from './demo-generations-store';
import {
  advanceDemoLiveEvents,
  syncDemoActiveSessions,
} from './demo-live-store';
import { useStreamSessions } from './selectors';

function deriveName(prompt: string, fallback: string, maxLength = 44): string {
  const first = prompt
    .trim()
    .split(/[.!?\n]/)[0]
    ?.replace(/\s+/g, ' ')
    .trim();
  const base = first || fallback;
  if (base.length <= maxLength) return base;
  return `${base.slice(0, maxLength - 1).trimEnd()}…`;
}

function assetOrigin(): string {
  if (typeof window === 'undefined') return 'https://cdn.donaraid.example';
  const origin = window.location.origin;
  try {
    const url = new URL(origin);
    if (url.hostname === 'localhost') url.hostname = '127.0.0.1';
    return url.origin;
  } catch {
    return 'https://cdn.donaraid.example';
  }
}

/**
 * Headless timer for the local demo parts (generations and test events).
 * Server-backed resources are owned by TanStack Query; this only advances the
 * isolated browser demo stores while something is active.
 */
export function DashboardRuntimeProvider({
  children,
}: {
  readonly children: ReactNode;
}) {
  const queryClient = useQueryClient();
  const sessions = useStreamSessions();
  const processingRef = useRef(new Set<string>());

  useEffect(() => {
    syncDemoActiveSessions(sessions);
  }, [sessions]);

  useEffect(() => {
    const tick = () => {
      const now = Date.now();
      advanceDemoGenerations(now);
      advanceDemoLiveEvents(now);

      const demoState = getDemoGenerationsSnapshot();
      if (demoState.pendingCompletions.length === 0) return;
      for (const generationId of demoState.pendingCompletions) {
        if (processingRef.current.has(generationId)) continue;
        const generation = demoState.generations.find(
          (item) => item.id === generationId,
        );
        if (!generation) continue;
        processingRef.current.add(generationId);
        const base = assetOrigin();
        const modelUrl = `${base}/characters/bolt.glb`;
        const previewUrl = `${base}/characters/bolt-cutout.webp`;
        void (async () => {
          try {
            if (generation.type === 'character') {
              const dto = characterDtoSchema.parse(
                await apiPost('/users/me/characters', {
                  name: deriveName(generation.prompt, 'New character'),
                  description: generation.prompt,
                  model_url: modelUrl,
                  preview_url: previewUrl,
                  is_public: false,
                }),
              );
              completeDemoGeneration(generationId, { characterId: dto.id });
              void queryClient.invalidateQueries({
                queryKey: queryKeys.characters,
              });
              void queryClient.invalidateQueries({
                queryKey: queryKeys.collections,
              });
            } else if (generation.character_id) {
              const dto = animationDtoSchema.parse(
                await apiPost('/users/me/animations', {
                  character_id: generation.character_id,
                  name: deriveName(generation.prompt, 'New animation', 60),
                  description: generation.prompt,
                  file_url: modelUrl,
                  duration_ms: 3000,
                }),
              );
              completeDemoGeneration(generationId, { animationId: dto.id });
              void queryClient.invalidateQueries({
                queryKey: queryKeys.animations,
              });
            } else {
              failDemoGeneration(
                generationId,
                'The target character no longer exists.',
              );
            }
          } catch (error) {
            failDemoGeneration(generationId, toApiErrorMessage(error));
          } finally {
            processingRef.current.delete(generationId);
          }
        })();
      }
    };

    tick();
    const timer = window.setInterval(tick, 300);
    return () => window.clearInterval(timer);
  }, [queryClient]);

  return <>{children}</>;
}
