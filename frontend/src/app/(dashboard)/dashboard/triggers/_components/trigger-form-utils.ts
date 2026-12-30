import { EVENT_PRESETS } from '../../../_lib/live';
import type { TriggerFormValues } from '../../../_lib/schemas';
import type {
  LiveEventType,
  LivePlatform,
  LiveTrigger,
  LiveTriggerInput,
} from '../../../_lib/types';

export function initialTriggerValues(
  trigger: LiveTrigger | null,
  defaultCharacterId: string,
): TriggerFormValues {
  return {
    character_id: trigger?.character_id ?? defaultCharacterId,
    platform: trigger?.platform ?? 'tiktok_live',
    event_type: trigger?.event_type ?? 'gift',
    event_key: trigger?.event_key ?? '',
    event_name: trigger?.event_name ?? '',
    animation_id: trigger?.animation_id ?? '',
    line: trigger?.line ?? '',
    cooldown_seconds: trigger?.cooldown_seconds ?? 0,
    priority: trigger?.priority ?? 0,
    is_enabled: trigger?.is_enabled ?? true,
  };
}

export function buildTriggerInput(values: TriggerFormValues): LiveTriggerInput {
  return {
    character_id: values.character_id,
    platform: values.platform,
    event_type: values.event_type,
    event_key:
      values.event_type === 'subscription' ? 'default' : values.event_key,
    event_name: values.event_name,
    animation_id: values.animation_id || null,
    line: values.line,
    cooldown_seconds: values.cooldown_seconds,
    priority: values.priority,
    is_enabled: values.is_enabled,
  };
}

export function presetNameUpdate(
  currentName: string,
  key: string,
  platform: LivePlatform,
  eventType: LiveEventType,
): string | null {
  const normalizedKey = eventType === 'subscription' ? 'default' : key.trim();
  const preset = EVENT_PRESETS[platform].find(
    (item) =>
      item.eventType === eventType &&
      item.key.toLowerCase() === normalizedKey.toLowerCase(),
  );
  if (!preset) return null;
  const trimmed = currentName.trim().toLowerCase();
  const matchesAnyPresetName = EVENT_PRESETS[platform].some(
    (item) =>
      item.eventType === eventType && item.name.toLowerCase() === trimmed,
  );
  if (!trimmed || matchesAnyPresetName) return preset.name;
  return null;
}
