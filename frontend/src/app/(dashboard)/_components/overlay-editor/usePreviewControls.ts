'use client';

import { useCallback, useMemo, useRef, useState, type RefObject } from 'react';
import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import type { EventPreset } from '../../_lib/live';
import type { Animation, LivePlatform, LiveTrigger } from '../../_lib/types';
import type {
  OverlayEffectsSettings,
  OverlayEventType,
} from '@/app/overlay/_lib/scene-config';
import {
  PREVIEW_ASPECTS,
  type Message,
  type PreviewAspect,
} from './editor-utils';
import {
  buildPreviewEventMessage,
  type PreviewEventInput,
} from './preview-message-builders';

export interface PreviewController {
  readonly aspect: PreviewAspect;
  readonly setAspect: (aspect: PreviewAspect) => void;
  readonly previewCollapsed: boolean;
  readonly setPreviewCollapsed: (updater: (value: boolean) => boolean) => void;
  readonly frameClass: string | undefined;
  readonly previewClip: BoltClipId;
  readonly setPreviewClip: (clip: BoltClipId) => void;
  readonly previewPlatform: LivePlatform;
  readonly setPreviewPlatform: (platform: LivePlatform) => void;
  readonly previewNotice: Message | null;
  readonly setPreviewNotice: (message: Message | null) => void;
  readonly customEventType: OverlayEventType;
  readonly setCustomEventType: (type: OverlayEventType) => void;
  readonly customEventKey: string;
  readonly setCustomEventKey: (key: string) => void;
  readonly customActor: string;
  readonly setCustomActor: (actor: string) => void;
  readonly previewFrameRef: RefObject<HTMLIFrameElement | null>;
  readonly sendPreviewClip: (clip: BoltClipId) => void;
  readonly handlePreviewPreset: (preset: EventPreset) => void;
  readonly handleCustomPreview: () => void;
}

export function usePreviewControls({
  characterId,
  effects,
  liveTriggers,
  animations,
}: {
  readonly characterId: string;
  readonly effects: OverlayEffectsSettings;
  readonly liveTriggers: readonly LiveTrigger[];
  readonly animations: readonly Animation[];
}): PreviewController {
  const [aspect, setAspect] = useState<PreviewAspect>('9:16');
  const [previewCollapsed, setPreviewCollapsed] = useState(false);
  const [previewClip, setPreviewClip] = useState<BoltClipId>('wave');
  const [previewPlatform, setPreviewPlatform] =
    useState<LivePlatform>('tiktok_live');
  const [previewNotice, setPreviewNotice] = useState<Message | null>(null);
  const [customEventType, setCustomEventType] =
    useState<OverlayEventType>('gift');
  const [customEventKey, setCustomEventKey] = useState('');
  const [customActor, setCustomActor] = useState('');
  const previewFrameRef = useRef<HTMLIFrameElement>(null);

  const sendPreviewClip = useCallback((clip: BoltClipId) => {
    previewFrameRef.current?.contentWindow?.postMessage(
      { type: 'donaraid:preview-clip', clip },
      window.location.origin,
    );
  }, []);

  const sendPreviewEvent = useCallback(
    (input: PreviewEventInput) => {
      const result = buildPreviewEventMessage({
        input,
        characterId,
        previewPlatform,
        liveTriggers,
        animations,
        effects,
      });
      setPreviewNotice(result.notice);
      if (result.ok) {
        previewFrameRef.current?.contentWindow?.postMessage(
          result.message,
          window.location.origin,
        );
      }
    },
    [animations, characterId, effects, liveTriggers, previewPlatform],
  );

  const handlePreviewPreset = useCallback(
    (preset: EventPreset) => {
      sendPreviewEvent({
        eventType: preset.eventType,
        eventKey: preset.key,
        eventName: preset.name,
        quantity: preset.quantity ?? null,
        coinValue: preset.coinValue ?? null,
        amount: preset.amount ?? null,
        currency: preset.currency ?? null,
      });
    },
    [sendPreviewEvent],
  );

  const handleCustomPreview = useCallback(() => {
    sendPreviewEvent({
      eventType: customEventType,
      eventKey: customEventKey,
      actorUsername: customActor,
      quantity: customEventType === 'gift' ? 1 : null,
    });
  }, [customActor, customEventKey, customEventType, sendPreviewEvent]);

  const frameClass = useMemo(
    () => PREVIEW_ASPECTS.find((item) => item.id === aspect)?.frameClass,
    [aspect],
  );

  return useMemo(
    () => ({
      aspect,
      setAspect,
      previewCollapsed,
      setPreviewCollapsed,
      frameClass,
      previewClip,
      setPreviewClip,
      previewPlatform,
      setPreviewPlatform,
      previewNotice,
      setPreviewNotice,
      customEventType,
      setCustomEventType,
      customEventKey,
      setCustomEventKey,
      customActor,
      setCustomActor,
      previewFrameRef,
      sendPreviewClip,
      handlePreviewPreset,
      handleCustomPreview,
    }),
    [
      aspect,
      previewCollapsed,
      frameClass,
      previewClip,
      previewPlatform,
      previewNotice,
      customEventType,
      customEventKey,
      customActor,
      sendPreviewClip,
      handlePreviewPreset,
      handleCustomPreview,
    ],
  );
}
