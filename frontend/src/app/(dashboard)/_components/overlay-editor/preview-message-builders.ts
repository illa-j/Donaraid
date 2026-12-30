import {
  animationClipLabel,
  resolveAnimationClip,
} from '@/app/overlay/_lib/animation-clips';
import {
  EVENT_EFFECT_OPTIONS,
  EVENT_TYPE_LABELS,
  resolveEventReaction,
  type OverlayEffectsSettings,
  type OverlayEventType,
} from '@/app/overlay/_lib/scene-config';
import { PLATFORM_LABELS } from '../../_lib/live';
import { findMatchingTrigger } from '../../_lib/trigger-matching';
import type { Animation, LiveTrigger, LivePlatform } from '../../_lib/types';
import { createPreviewEventId, type Message } from './editor-utils';

export interface PreviewEventInput {
  readonly eventType: OverlayEventType;
  readonly eventKey: string;
  readonly eventName?: string;
  readonly actorUsername?: string;
  readonly quantity?: number | null;
  readonly coinValue?: number | null;
  readonly amount?: number | null;
  readonly currency?: string | null;
}

export function buildPreviewEventMessage(params: {
  readonly input: PreviewEventInput;
  readonly characterId: string;
  readonly previewPlatform: LivePlatform;
  readonly liveTriggers: readonly LiveTrigger[];
  readonly animations: readonly Animation[];
  readonly effects: OverlayEffectsSettings;
}):
  | {
      readonly ok: true;
      readonly message: Record<string, unknown>;
      readonly notice: Message;
    }
  | { readonly ok: false; readonly notice: Message } {
  const { input, characterId, previewPlatform, liveTriggers, animations } =
    params;
  const key =
    input.eventType === 'subscription' ? 'default' : input.eventKey.trim();
  if (!key) {
    return {
      ok: false,
      notice: {
        tone: 'error',
        text: 'Enter an event key before sending a preview event.',
      },
    };
  }
  const trigger = findMatchingTrigger(
    { live_triggers: liveTriggers },
    characterId,
    previewPlatform,
    input.eventType,
    key,
  );
  if (!trigger) {
    return {
      ok: false,
      notice: {
        tone: 'error',
        text: `No enabled trigger matches ${EVENT_TYPE_LABELS[input.eventType]} “${key}” on ${PLATFORM_LABELS[previewPlatform]} for this character. Create or enable one in Triggers first.`,
      },
    };
  }
  const animation = trigger.animation_id
    ? animations.find((item) => item.id === trigger.animation_id)
    : undefined;
  const clip = resolveAnimationClip(animation ?? null);
  const eventId = createPreviewEventId();
  const effect = resolveEventReaction(
    params.effects,
    input.eventType,
    trigger.id,
    eventId,
    [],
  );
  const effectLabel =
    EVENT_EFFECT_OPTIONS.find((option) => option.id === effect)?.label ??
    'No reaction';
  const eventName = input.eventName?.trim() || trigger.event_name;
  return {
    ok: true,
    message: {
      type: 'donaraid:preview-event',
      event: {
        event_id: eventId,
        platform: previewPlatform,
        event_type: input.eventType,
        event_key: key,
        event_name: eventName,
        actor_username: input.actorUsername?.trim() || 'preview_viewer',
        quantity: input.quantity ?? null,
        coin_value: input.coinValue ?? null,
        amount: input.amount ?? null,
        currency: input.currency ?? null,
      },
      trigger,
      animation: animation ?? null,
    },
    notice: {
      tone: 'ok',
      text: `Preview sent: ${eventName} → ${trigger.event_name} · ${clip ? `${animationClipLabel(clip)} clip` : 'line only'} · ${effect === 'none' ? 'no reaction' : `${effectLabel} reaction`}.`,
    },
  };
}
