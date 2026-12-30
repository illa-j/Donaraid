import { memo } from 'react';
import { formatDateTime } from '../../../_lib/format';
import type { LiveEvent } from '../../../_lib/types';
import {
  EventTypeBadge,
  LiveEventStatusBadge,
  PlatformBadge,
} from '../../../_components/StatusBadge';

function eventValueLabel(event: LiveEvent): string {
  const parts: string[] = [];
  if (event.actor_username || event.actor_display_name) {
    parts.push(
      `@${event.actor_username ?? event.actor_display_name ?? 'unknown'}`,
    );
  }
  return parts.join('');
}

function EventCardInner({
  event,
  overlayLabel,
}: {
  readonly event: LiveEvent;
  readonly overlayLabel: string | undefined;
}) {
  const actorLabel = (() => {
    const displayName = event.actor_display_name;
    const username = event.actor_username;
    if (
      displayName &&
      username &&
      displayName.toLowerCase() !== username.toLowerCase()
    ) {
      return `${displayName} (@${username})`;
    }
    return `@${username ?? displayName ?? 'unknown'}`;
  })();
  const amountParts: string[] = [];
  if (event.coin_value !== null) amountParts.push(`${event.coin_value} coins`);
  if (event.amount !== null) {
    amountParts.push(`${event.currency ?? 'USD'} ${event.amount.toFixed(2)}`);
  }
  const amountLabel = amountParts.length > 0 ? amountParts.join(' · ') : '—';

  return (
    <li className="dash-card p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <LiveEventStatusBadge status={event.status} />
        <EventTypeBadge eventType={event.event_type} />
        <PlatformBadge platform={event.platform} />
        {eventValueLabel(event) ? (
          <span className="ml-auto border-2 border-ink bg-mist px-2 py-1 text-[12px] font-extrabold text-ink">
            {eventValueLabel(event)}
          </span>
        ) : null}
      </div>
      <div className="mt-3 flex flex-wrap items-baseline gap-x-2 gap-y-1">
        <h2 className="text-[17px] font-extrabold break-words text-ink">
          {event.event_name}
        </h2>
        <code className="border border-ink/20 bg-mist px-1.5 py-0.5 font-mono text-[11px] font-semibold text-ink/75">
          {event.event_key}
        </code>
      </div>
      <p className="mt-1 text-[13px] font-semibold break-words text-ink/65">
        From {actorLabel}
      </p>
      <dl className="mt-4 grid gap-x-5 gap-y-3 border-t-2 border-dashed border-ink/10 pt-4 text-[12px] sm:grid-cols-2 xl:grid-cols-5">
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Overlay
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">
            {overlayLabel ?? 'Deleted overlay'}
            <span className="mt-0.5 block font-mono text-[10px] font-semibold text-ink/50">
              {event.overlay_id}
            </span>
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Actor
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">{actorLabel}</dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Quantity
          </dt>
          <dd className="mt-1 font-bold text-ink">
            {event.quantity !== null ? `×${event.quantity}` : '—'}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Amount
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">{amountLabel}</dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Occurred at
          </dt>
          <dd className="mt-1 font-semibold text-ink">
            {formatDateTime(event.occurred_at)}
            {event.processed_at ? (
              <span className="mt-0.5 block text-ink/65">
                Processed {formatDateTime(event.processed_at)}
              </span>
            ) : null}
          </dd>
        </div>
      </dl>
      {event.status === 'ignored' ? (
        <p className="mt-4 text-[12px] font-semibold text-ink/60">
          No enabled trigger matched this event when it arrived.
        </p>
      ) : event.status === 'failed' ? (
        <p className="mt-4 text-[12px] font-semibold text-ink/60">
          The event could not be queued — check that its overlay and channel
          were active.
        </p>
      ) : null}
    </li>
  );
}

export const EventCard = memo(EventCardInner);
