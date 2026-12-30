import type { LiveEventType, LivePlatform, LiveTrigger } from './types';

export function findMatchingTriggers(
  state: { readonly live_triggers: readonly LiveTrigger[] },
  characterId: string,
  platform: LivePlatform,
  eventType: LiveEventType,
  eventKey: string,
): LiveTrigger[] {
  const key = eventKey.trim().toLowerCase();
  return state.live_triggers
    .filter(
      (trigger) =>
        trigger.character_id === characterId &&
        trigger.platform === platform &&
        trigger.event_type === eventType &&
        trigger.is_enabled &&
        trigger.event_key.trim().toLowerCase() === key,
    )
    .sort(
      (a, b) =>
        b.priority - a.priority ||
        a.created_at.localeCompare(b.created_at) ||
        a.id.localeCompare(b.id),
    );
}

export function findMatchingTrigger(
  state: { readonly live_triggers: readonly LiveTrigger[] },
  characterId: string,
  platform: LivePlatform,
  eventType: LiveEventType,
  eventKey: string,
): LiveTrigger | null {
  return (
    findMatchingTriggers(
      state,
      characterId,
      platform,
      eventType,
      eventKey,
    )[0] ?? null
  );
}
