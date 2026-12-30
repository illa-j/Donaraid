'use client';

import { memo } from 'react';
import { formatDateTime } from '../../../_lib/format';
import type { LiveEvent, LiveTrigger } from '../../../_lib/types';
import {
  EventTypeBadge,
  LiveEventStatusBadge,
} from '../../../_components/StatusBadge';

function LiveFeedItemInner({
  event,
  trigger,
}: {
  readonly event: LiveEvent;
  readonly trigger: LiveTrigger | undefined;
}) {
  return (
    <li className="py-3 first:pt-0 last:pb-0">
      <div className="flex flex-wrap items-center gap-2">
        <EventTypeBadge eventType={event.event_type} />
        <LiveEventStatusBadge status={event.status} />
        <span className="ml-auto text-[11px] font-semibold text-ink/60">
          {formatDateTime(event.occurred_at)}
        </span>
      </div>
      <p className="mt-2 text-[14px] font-extrabold break-words text-ink">
        {event.event_name}{' '}
        <span className="font-mono text-[11px] font-semibold text-ink/60">
          {event.event_key}
        </span>
      </p>
      <p className="mt-0.5 text-[12px] font-semibold break-words text-ink/65">
        @{event.actor_username}
        {trigger ? ` · ${trigger.event_name}` : ' · no trigger'}
        {event.quantity ? ` · ×${event.quantity}` : ''}
        {event.coin_value !== null ? ` · ${event.coin_value} coins` : ''}
        {event.amount !== null
          ? ` · ${event.currency ?? 'USD'} ${event.amount.toFixed(2)}`
          : ''}
      </p>
    </li>
  );
}

export const LiveFeedItem = memo(LiveFeedItemInner);
