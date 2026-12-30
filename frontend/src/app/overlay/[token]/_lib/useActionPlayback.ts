'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import type { OverlayAction } from '@/app/(dashboard)/_lib/types';

export const DEFAULT_ACTION_DURATION_MS = 3000;

export function resolveActionDurationMs(
  action: Pick<OverlayAction, 'duration_ms'>,
): number {
  return typeof action.duration_ms === 'number' && action.duration_ms > 0
    ? action.duration_ms
    : DEFAULT_ACTION_DURATION_MS;
}

export interface ActionPlaybackOptions {
  readonly getClipName?: (action: OverlayAction) => string | null;
  readonly availableClips?: readonly string[];
}

export function useActionPlayback(
  acknowledge: (actionId: string) => void,
  options: ActionPlaybackOptions = {},
) {
  const [activeAction, setActiveAction] = useState<OverlayAction | null>(null);
  const activeRef = useRef<OverlayAction | null>(null);
  const pendingRef = useRef<OverlayAction[]>([]);
  const seenRef = useRef<Set<string>>(new Set());
  const acknowledgeRef = useRef(acknowledge);
  const { getClipName, availableClips } = options;

  useEffect(() => {
    acknowledgeRef.current = acknowledge;
  }, [acknowledge]);

  const finishActive = useCallback((actionId?: string) => {
    const current = activeRef.current;
    if (!current || (actionId && current.action_id !== actionId)) return;
    activeRef.current = null;
    setActiveAction(null);
    acknowledgeRef.current(current.action_id);
    const next = pendingRef.current.shift();
    if (next) {
      activeRef.current = next;
      setActiveAction(next);
    }
  }, []);

  const receiveAction = useCallback((action: OverlayAction) => {
    if (seenRef.current.has(action.action_id)) {
      const isActive = activeRef.current?.action_id === action.action_id;
      const isPending = pendingRef.current.some(
        (item) => item.action_id === action.action_id,
      );
      // A completed action can be resent after a reconnect before its ack was
      // delivered. Re-ack without replaying so the server queue keeps moving.
      if (!isActive && !isPending) {
        acknowledgeRef.current(action.action_id);
      }
      return;
    }
    seenRef.current.add(action.action_id);
    if (activeRef.current) {
      pendingRef.current.push(action);
      return;
    }
    activeRef.current = action;
    setActiveAction(action);
  }, []);

  const activeClipName = activeAction
    ? (getClipName?.(activeAction)?.trim() ?? null)
    : null;
  const clipAvailable = Boolean(
    activeClipName &&
    activeClipName !== 'idle' &&
    availableClips?.includes(activeClipName),
  );

  useEffect(() => {
    if (!activeAction || clipAvailable) return;
    const timer = window.setTimeout(() => {
      finishActive(activeAction.action_id);
    }, resolveActionDurationMs(activeAction));
    return () => window.clearTimeout(timer);
  }, [activeAction, clipAvailable, finishActive]);

  const handleClipFinished = useCallback(
    (clip: string) => {
      const current = activeRef.current;
      if (!current) return;
      const expected = getClipName?.(current)?.trim() ?? null;
      if (!expected || clip.trim() !== expected) return;
      finishActive(current.action_id);
    },
    [finishActive, getClipName],
  );

  return { activeAction, receiveAction, handleClipFinished };
}
