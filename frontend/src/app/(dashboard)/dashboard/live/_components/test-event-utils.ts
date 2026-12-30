import type {
  LiveEventResult,
  LivePlatform,
  LiveTrigger,
} from '../../../_lib/types';
import type { TestEventFormValues } from '../../../_lib/schemas';

export function buildTestEventInput(
  values: TestEventFormValues,
  platform: LivePlatform,
) {
  const quantityValue =
    values.event_type === 'gift' ? Number(values.quantity) : null;
  const usesCoins = platform === 'tiktok_live' && values.event_type === 'gift';
  const coinValue =
    usesCoins && values.coin_value !== '' ? Number(values.coin_value) : null;
  const usesAmount =
    platform === 'youtube' &&
    (values.event_type === 'gift' || values.event_type === 'paid_subscription');
  const amount =
    usesAmount && values.amount !== '' ? Number(values.amount) : null;
  return {
    platform,
    event_type: values.event_type,
    event_key:
      values.event_type === 'subscription' ? 'default' : values.event_key,
    event_name: values.event_name || undefined,
    actor_username: values.actor_username || undefined,
    external_event_id: values.external_event_id || undefined,
    quantity: quantityValue,
    coin_value: coinValue,
    amount,
    currency: usesAmount ? values.currency.toUpperCase() || null : null,
  };
}

export function resolveTestEventMessage(
  result: LiveEventResult,
  triggers: readonly LiveTrigger[],
) {
  if (!result.ok) {
    return {
      tone: 'error' as const,
      text: result.error ?? 'Could not process the test event.',
    };
  }
  if (result.duplicate) {
    return {
      tone: 'warn' as const,
      text: 'Duplicate external event ID — ignored by idempotency.',
    };
  }
  if (result.matched && result.event) {
    const triggerName =
      triggers.find((trigger) => trigger.id === result.event?.trigger_id)
        ?.event_name ?? 'trigger';
    return {
      tone: 'ok' as const,
      text: `Event received from @${result.event.actor_username}. Trigger “${triggerName}” matched — sending to the overlay.`,
    };
  }
  if (result.event?.trigger_id) {
    const trigger = triggers.find(
      (item) => item.id === result.event?.trigger_id,
    );
    return {
      tone: 'warn' as const,
      text: `Ignored: trigger “${trigger?.event_name ?? 'matched rule'}” is on cooldown (${trigger?.cooldown_seconds ?? 0}s between plays). Nothing was queued.`,
    };
  }
  return {
    tone: 'warn' as const,
    text: 'Ignored: no enabled trigger matches this event yet. The event is logged in the journal, but nothing was sent to the overlay.',
  };
}
