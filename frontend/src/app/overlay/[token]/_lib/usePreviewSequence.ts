'use client';

import { useEffect, useRef, useState } from 'react';
import type {
  Animation,
  LiveEvent,
  LiveTrigger,
} from '@/app/(dashboard)/_lib/types';
import {
  resolveEventReaction,
  type EventEffectId,
  type OverlayEffectsSettings,
} from '../../_lib/scene-config';
import {
  parsePreviewAnimation,
  parsePreviewPayload,
  parsePreviewTrigger,
} from './preview-event';
import { buildPreviewEvent } from './overlay-live-utils';

export interface PreviewSequence {
  readonly event: LiveEvent;
  readonly trigger: LiveTrigger;
  readonly animation: Animation | undefined;
  readonly effect: EventEffectId;
}

export function usePreviewSequence(
  animations: readonly Animation[],
  effects: OverlayEffectsSettings,
): PreviewSequence | null {
  const [preview, setPreview] = useState<PreviewSequence | null>(null);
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
      const event = buildPreviewEvent(
        payload.eventId,
        payload.platform,
        payload.eventType,
        payload.eventKey,
        payload.eventName ?? trigger.event_name,
        payload.actorUsername,
        payload.quantity,
        payload.coinValue,
        payload.amount,
        payload.currency,
        trigger.id,
      );
      setPreview({ event, trigger, animation, effect });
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
