'use client';

import { useEffect, useRef, useState } from 'react';
import type { Animation } from '@/app/(dashboard)/_lib/types';
import type { OverlaySceneCue } from '../../_lib/cue';
import {
  resolveEventReaction,
  type OverlayEffectsSettings,
} from '../../_lib/scene-config';
import {
  parsePreviewAnimation,
  parsePreviewPayload,
  parsePreviewTrigger,
} from './preview-event';

export function usePreviewSequence(
  animations: readonly Animation[],
  effects: OverlayEffectsSettings,
): OverlaySceneCue | null {
  const [preview, setPreview] = useState<OverlaySceneCue | null>(null);
  const previewTimer = useRef<number | null>(null);

  useEffect(() => {
    const handleMessage = (message: MessageEvent) => {
      if (message.origin !== window.location.origin) return;
      const data: unknown = message.data;
      if (!data || typeof data !== 'object') return;
      const record = data as {
        type?: unknown;
        event?: unknown;
        trigger?: unknown;
        animation?: unknown;
      };
      if (record.type !== 'donaraid:preview-event') return;
      const payload = parsePreviewPayload(record.event);
      if (!payload) return;
      const trigger = parsePreviewTrigger(record.trigger);
      if (!trigger) return;
      const animation =
        parsePreviewAnimation(record.animation) ??
        (trigger.animation_id
          ? animations.find((item) => item.id === trigger.animation_id)
          : undefined);
      const effect = resolveEventReaction(
        effects,
        payload.eventType,
        trigger.id,
        payload.eventId,
        [],
      );
      const eventName = payload.eventName ?? trigger.event_name;
      setPreview({
        id: payload.eventId,
        meta: `${eventName} · ${payload.actorUsername}`,
        line: trigger.line,
        animation,
        effect,
      });
      if (previewTimer.current) window.clearTimeout(previewTimer.current);
      previewTimer.current = window.setTimeout(() => {
        setPreview(null);
        previewTimer.current = null;
      }, 2800);
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [animations, effects]);

  useEffect(
    () => () => {
      if (previewTimer.current) window.clearTimeout(previewTimer.current);
    },
    [],
  );

  return preview;
}
