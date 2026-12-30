import type {
  LiveEventIngestInput,
  LiveEventIngestResponse,
  LivePlatform,
  LiveTrigger,
} from '../../../_lib/types';
import type { TestEventFormValues } from '../../../_lib/schemas';

export function buildTestEventInput(
  values: TestEventFormValues,
  platform: LivePlatform,
): LiveEventIngestInput {
  const quantityValue =
    values.event_type === 'gift' && values.quantity !== ''
      ? Number(values.quantity)
      : null;
  const usesCoins = platform === 'tiktok_live' && values.event_type === 'gift';
  const coinValue =
    usesCoins && values.coin_value !== '' ? Number(values.coin_value) : null;
  const usesAmount =
    platform === 'youtube' &&
    (values.event_type === 'gift' || values.event_type === 'paid_follow');
  const amount =
    usesAmount && values.amount !== '' ? Number(values.amount) : null;
  const currency =
    amount !== null ? values.currency.trim().toUpperCase() || 'USD' : null;
  return {
    event_id: values.external_event_id.trim() || undefined,
    type: values.event_type,
    event_key: values.event_key.trim(),
    event_name: values.event_name.trim() || undefined,
    actor_username: values.actor_username.trim() || undefined,
    quantity: quantityValue,
    coin_value: coinValue,
    amount,
    currency,
  };
}

export function resolveTestEventMessage(
  result: LiveEventIngestResponse,
  matchedTriggers: readonly LiveTrigger[],
) {
  if (result.duplicate) {
    return {
      tone: 'warn' as const,
      text: 'Duplicate event ID — ignored by idempotency.',
    };
  }
  if (result.status === 'ignored') {
    return {
      tone: 'warn' as const,
      text: 'Ignored: no enabled trigger matches this event yet. The event is logged in Live events, but nothing was queued for the overlay.',
    };
  }
  if (result.status === 'failed') {
    return {
      tone: 'error' as const,
      text: 'The event could not be queued. Check that the overlay and its channel are active.',
    };
  }
  const actions = result.actions_created;
  const names = matchedTriggers.map((trigger) => `“${trigger.event_name}”`);
  const matchText =
    names.length > 0 ? ` Matched triggers: ${names.join(', ')}.` : '';
  return {
    tone: 'ok' as const,
    text: `Event accepted — ${actions} action${actions === 1 ? '' : 's'} queued for the overlay.${matchText}`,
  };
}
