import { EVENT_TYPES, PLATFORMS } from '@/app/(dashboard)/_lib/live';
import type {
  Animation,
  LiveEventType,
  LivePlatform,
  LiveTrigger,
} from '@/app/(dashboard)/_lib/types';

export interface PreviewEventPayload {
  readonly eventId: string;
  readonly platform: LivePlatform;
  readonly eventType: LiveEventType;
  readonly eventKey: string;
  readonly eventName: string | null;
  readonly actorUsername: string;
  readonly quantity: number | null;
  readonly coinValue: number | null;
  readonly amount: number | null;
  readonly currency: string | null;
}

function optionalString(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value.trim() : null;
}

export function parsePreviewPayload(raw: unknown): PreviewEventPayload | null {
  if (!raw || typeof raw !== 'object') return null;
  const record = raw as Record<string, unknown>;
  if (
    typeof record.platform !== 'string' ||
    !PLATFORMS.includes(record.platform as LivePlatform)
  ) {
    return null;
  }
  if (
    typeof record.event_type !== 'string' ||
    !EVENT_TYPES.includes(record.event_type as LiveEventType)
  ) {
    return null;
  }
  const eventKey =
    typeof record.event_key === 'string' ? record.event_key.trim() : '';
  if (!eventKey) return null;
  const eventId =
    typeof record.event_id === 'string' && record.event_id.trim()
      ? record.event_id.trim().slice(0, 120)
      : `preview_${Date.now()}`;
  const optionalNumber = (
    value: unknown,
    min: number,
    integer: boolean,
  ): number | null => {
    if (typeof value !== 'number' || !Number.isFinite(value) || value < min) {
      return null;
    }
    if (integer && !Number.isInteger(value)) return null;
    return value;
  };
  const amount = optionalNumber(record.amount, 0.01, false);
  const currencyRaw =
    typeof record.currency === 'string'
      ? record.currency.trim().toUpperCase().slice(0, 8)
      : '';
  const eventNameRaw =
    typeof record.event_name === 'string'
      ? record.event_name.trim().slice(0, 100)
      : '';
  const actorRaw =
    typeof record.actor_username === 'string'
      ? record.actor_username.trim().replace(/^@+/, '').slice(0, 255)
      : '';
  return {
    eventId,
    platform: record.platform as LivePlatform,
    eventType: record.event_type as LiveEventType,
    eventKey,
    eventName: eventNameRaw || null,
    actorUsername: actorRaw || 'preview_viewer',
    quantity: optionalNumber(record.quantity, 1, true),
    coinValue: optionalNumber(record.coin_value, 0, true),
    amount,
    currency: currencyRaw || (amount !== null ? 'USD' : null),
  };
}

export function parsePreviewTrigger(raw: unknown): LiveTrigger | null {
  if (!raw || typeof raw !== 'object') return null;
  const record = raw as Record<string, unknown>;
  if (
    typeof record.id !== 'string' ||
    typeof record.character_id !== 'string'
  ) {
    return null;
  }
  if (
    typeof record.platform !== 'string' ||
    typeof record.event_type !== 'string'
  ) {
    return null;
  }
  if (
    !PLATFORMS.includes(record.platform as LivePlatform) ||
    !EVENT_TYPES.includes(record.event_type as LiveEventType)
  ) {
    return null;
  }
  if (
    typeof record.event_key !== 'string' ||
    typeof record.event_name !== 'string'
  ) {
    return null;
  }
  return {
    id: record.id,
    user_id: typeof record.user_id === 'string' ? record.user_id : '',
    character_id: record.character_id,
    platform: record.platform as LivePlatform,
    event_type: record.event_type as LiveEventType,
    event_key: record.event_key,
    event_name: record.event_name,
    animation_id: optionalString(record.animation_id),
    line: optionalString(record.line),
    queue_ttl_seconds:
      typeof record.queue_ttl_seconds === 'number'
        ? record.queue_ttl_seconds
        : 60,
    priority: typeof record.priority === 'number' ? record.priority : 0,
    is_enabled: record.is_enabled !== false,
    created_at: typeof record.created_at === 'string' ? record.created_at : '',
    updated_at: typeof record.updated_at === 'string' ? record.updated_at : '',
  };
}

export function parsePreviewAnimation(raw: unknown): Animation | null {
  if (!raw || typeof raw !== 'object') return null;
  const record = raw as Record<string, unknown>;
  if (
    typeof record.id !== 'string' ||
    typeof record.character_id !== 'string' ||
    typeof record.name !== 'string' ||
    typeof record.file_url !== 'string'
  ) {
    return null;
  }
  return {
    id: record.id,
    character_id: record.character_id,
    name: record.name,
    description: optionalString(record.description),
    file_url: record.file_url,
    duration_ms:
      typeof record.duration_ms === 'number' ? record.duration_ms : null,
    clip_name: optionalString(record.clip_name),
    is_loop: record.is_loop === true,
    created_at: typeof record.created_at === 'string' ? record.created_at : '',
    updated_at: typeof record.updated_at === 'string' ? record.updated_at : '',
  };
}
