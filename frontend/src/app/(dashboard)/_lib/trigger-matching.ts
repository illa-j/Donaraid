import type { LiveEventType, LivePlatform, LiveTrigger } from './types';

function normalizeEventKey(
  eventType: LiveEventType,
  key: string | null | undefined,
): string {
  if (eventType === 'subscription') return 'default';
  return (key ?? '').trim();
}

export function findMatchingTrigger(
  state: { readonly live_triggers: readonly LiveTrigger[] },
  characterId: string,
  platform: LivePlatform,
  eventType: LiveEventType,
  eventKey: string,
): LiveTrigger | null {
  const key = normalizeEventKey(eventType, eventKey).toLowerCase();
  const candidates = state.live_triggers
    .filter(
      (trigger) =>
        trigger.character_id === characterId &&
        trigger.platform === platform &&
        trigger.event_type === eventType &&
        trigger.is_enabled &&
        trigger.event_key.toLowerCase() === key,
    )
    .sort(
      (a, b) =>
        b.priority - a.priority ||
        a.created_at.localeCompare(b.created_at) ||
        a.id.localeCompare(b.id),
    );
  return candidates[0] ?? null;
}
