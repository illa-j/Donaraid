import { memo } from 'react';
import { formatDateTime } from '../../../_lib/format';
import type {
  Animation,
  Character,
  LiveEvent,
  LiveTrigger,
  StreamSession,
} from '../../../_lib/types';
import {
  EventTypeBadge,
  LiveEventStatusBadge,
  PlatformBadge,
} from '../../../_components/StatusBadge';

function eventValueLabel(event: LiveEvent): string | null {
  const parts: string[] = [];
  if (event.quantity !== null) parts.push(`×${event.quantity}`);
  if (event.coin_value !== null) parts.push(`${event.coin_value} coins`);
  if (event.amount !== null) {
    parts.push(`${event.currency ?? 'USD'} ${event.amount.toFixed(2)}`);
  }
  return parts.length > 0 ? parts.join(' · ') : null;
}

function EventCardInner({
  event,
  trigger,
  session,
  character,
  animation,
}: {
  readonly event: LiveEvent;
  readonly trigger: LiveTrigger | undefined;
  readonly session: StreamSession | undefined;
  readonly character: Character | undefined;
  readonly animation: Animation | undefined;
}) {
  const valueLabel = eventValueLabel(event);
  const displayName = event.actor_display_name;
  const username = event.actor_username;
  const actorLabel =
    displayName &&
    username &&
    displayName.toLowerCase() !== username.toLowerCase()
      ? `${displayName} (@${username})`
      : `@${username ?? displayName ?? 'unknown'}`;

  return (
    <li className="dash-card p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <LiveEventStatusBadge status={event.status} />
        <EventTypeBadge eventType={event.event_type} />
        <PlatformBadge platform={event.platform} />
        {valueLabel ? (
          <span className="ml-auto border-2 border-ink bg-mist px-2 py-1 text-[12px] font-extrabold text-ink">
            {valueLabel}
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
      <dl className="mt-4 grid gap-x-5 gap-y-3 border-t-2 border-dashed border-ink/10 pt-4 text-[12px] sm:grid-cols-2 xl:grid-cols-4">
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Trigger
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">
            {trigger ? trigger.event_name : 'No trigger'}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Character
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">
            {character?.name ?? 'Deleted character'}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Session
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">
            {session?.title || 'Live session'}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Timing
          </dt>
          <dd className="mt-1 font-semibold text-ink">
            <span className="block">
              Received {formatDateTime(event.occurred_at)}
            </span>
            {event.processed_at ? (
              <span className="mt-0.5 block text-ink/65">
                Processed {formatDateTime(event.processed_at)}
              </span>
            ) : (
              <span className="mt-0.5 block text-ink/65">Processing…</span>
            )}
          </dd>
        </div>
      </dl>
      {trigger ? (
        <div className="mt-4 border-l-4 border-mint bg-mist px-3 py-2.5">
          <p className="text-[13px] leading-relaxed font-semibold break-words text-ink">
            {trigger.line ? `“${trigger.line}”` : 'No line — animation only.'}
          </p>
          {animation ? (
            <p className="mt-1.5 text-[12px] font-bold text-ink/65">
              Animation: {animation.name}
            </p>
          ) : null}
          {event.status === 'ignored' ? (
            <p className="mt-1.5 text-[12px] font-bold text-[#92400e]">
              Trigger was on cooldown when this event arrived, so it was not
              queued.
            </p>
          ) : null}
        </div>
      ) : event.status === 'ignored' ? (
        <p className="mt-4 text-[12px] font-semibold text-ink/60">
          No enabled trigger matched this event at the time it arrived.
        </p>
      ) : event.status === 'failed' ? (
        <p className="mt-4 text-[12px] font-semibold text-ink/60">
          Playback failed before completion — the session ended or the
          trigger/overlay was disabled.
        </p>
      ) : null}
    </li>
  );
}

export const EventCard = memo(EventCardInner);
