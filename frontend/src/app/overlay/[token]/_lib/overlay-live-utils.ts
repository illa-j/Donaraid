import type {
  Animation,
  LiveEvent,
  LiveTrigger,
  StreamSession,
} from '@/app/(dashboard)/_lib/types';
import type { DemoLiveState } from '@/app/(dashboard)/_lib/demo-live-store';
import {
  resolveEventReaction,
  type EventEffectId,
  type OverlayEffectsSettings,
} from '../../_lib/scene-config';

export interface LiveHighlight {
  readonly queuedEvent: LiveEvent | null;
  readonly trigger: LiveTrigger | null;
  readonly animation: Animation | undefined;
  readonly effect: EventEffectId;
}

export function findActiveDemoSession(
  state: DemoLiveState,
  overlayId: string,
): StreamSession | null {
  return (
    Object.values(state.activeSessions).find(
      (item) => item.overlay_id === overlayId && item.status === 'live',
    ) ?? null
  );
}

export function resolveLiveHighlight(
  demoState: DemoLiveState,
  overlayId: string,
  animations: readonly Animation[],
  effects: OverlayEffectsSettings,
): LiveHighlight {
  const overlayEvents = demoState.events.filter(
    (event) => demoState.meta[event.id]?.overlayId === overlayId,
  );
  const queuedEvent =
    [...overlayEvents]
      .filter((event) => event.status === 'queued')
      .sort((a, b) => b.occurred_at.localeCompare(a.occurred_at))[0] ?? null;
  if (!queuedEvent) {
    return {
      queuedEvent: null,
      trigger: null,
      animation: undefined,
      effect: 'none',
    };
  }
  const meta = demoState.meta[queuedEvent.id];
  const trigger = meta?.trigger ?? null;
  const animation = trigger?.animation_id
    ? (animations.find((item) => item.id === trigger.animation_id) ??
      meta?.animation ??
      undefined)
    : (meta?.animation ?? undefined);
  let effect: EventEffectId = 'none';
  if (trigger) {
    const previousEventIds = overlayEvents
      .filter(
        (event) =>
          event.id !== queuedEvent.id &&
          event.trigger_id === queuedEvent.trigger_id &&
          event.status !== 'ignored',
      )
      .sort(
        (a, b) =>
          a.occurred_at.localeCompare(b.occurred_at) ||
          a.id.localeCompare(b.id),
      )
      .map((event) => event.id);
    effect = resolveEventReaction(
      effects,
      queuedEvent.event_type,
      queuedEvent.trigger_id,
      queuedEvent.id,
      previousEventIds,
    );
  }
  return { queuedEvent, trigger, animation, effect };
}

export function buildPreviewEvent(
  eventId: string,
  platform: LiveEvent['platform'],
  eventType: LiveEvent['event_type'],
  eventKey: string,
  eventName: string | null,
  actorUsername: string,
  quantity: number | null,
  coinValue: number | null,
  amount: number | null,
  currency: string | null,
  triggerId: string,
): LiveEvent {
  const now = new Date().toISOString();
  return {
    id: eventId,
    session_id: 'preview_session',
    platform,
    event_type: eventType,
    external_event_id: eventId,
    actor_external_id: null,
    actor_username: actorUsername,
    actor_display_name: actorUsername,
    event_key: eventKey,
    event_name: eventName ?? '',
    quantity,
    coin_value: coinValue,
    amount,
    currency,
    trigger_id: triggerId,
    status: 'queued',
    occurred_at: now,
    processed_at: null,
    created_at: now,
    updated_at: now,
  };
}
