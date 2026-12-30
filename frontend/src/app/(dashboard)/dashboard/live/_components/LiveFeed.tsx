'use client';

import Link from 'next/link';
import { memo, useMemo } from 'react';
import {
  useAnimations,
  useLiveEvents,
  useLiveTriggers,
} from '../../../_lib/selectors';
import type { StreamSession } from '../../../_lib/types';
import { LiveFeedItem } from './LiveFeedItem';
import { DashIcon } from '../../../_components/DashIcon';

function LiveFeedInner({ session }: { readonly session: StreamSession }) {
  const liveEvents = useLiveEvents();
  const liveTriggers = useLiveTriggers();
  const animations = useAnimations();
  const events = useMemo(
    () =>
      liveEvents
        .filter((event) => event.session_id === session.id)
        .sort((a, b) => b.occurred_at.localeCompare(a.occurred_at)),
    [liveEvents, session.id],
  );
  const queued = events.find((event) => event.status === 'queued');
  const queuedTrigger = queued?.trigger_id
    ? liveTriggers.find((item) => item.id === queued.trigger_id)
    : undefined;
  const queuedAnimation = queuedTrigger?.animation_id
    ? animations.find((item) => item.id === queuedTrigger.animation_id)
    : undefined;
  const pendingCount = events.filter(
    (event) => event.status === 'received' || event.status === 'queued',
  ).length;

  return (
    <div className="flex flex-col gap-6">
      <section className="dash-card overflow-hidden">
        <div className="on-dark border-b-2 border-ink bg-ink p-5 text-white">
          <p className="font-pixel text-[8px] tracking-[0.1em] text-mint uppercase">
            On the overlay
          </p>
          {queued ? (
            <div className="mt-3">
              <p className="text-[12px] font-bold text-white/65">
                Now playing · {queued.event_name} from{' '}
                {queued.actor_display_name ?? queued.actor_username}
              </p>
              {queuedTrigger?.line ? (
                <p className="mt-1.5 text-[17px] leading-snug font-extrabold text-white">
                  “{queuedTrigger.line}”
                </p>
              ) : (
                <p className="mt-1.5 text-[15px] font-bold text-white">
                  Animation only — no line set.
                </p>
              )}
              {queuedAnimation ? (
                <span className="mt-3 inline-flex border-2 border-ink bg-mint px-2 py-1 text-[12px] font-extrabold text-ink">
                  {queuedAnimation.name}
                </span>
              ) : null}
            </div>
          ) : (
            <p className="mt-3 text-[14px] leading-relaxed font-semibold text-white/75">
              Waiting for a queued event. Matched events stay in the queue for
              about 2 seconds while the overlay plays the animation and line.
            </p>
          )}
        </div>
        <div className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[18px] font-extrabold text-ink">
              Session feed
            </h2>
            <span className="dash-badge dash-badge--neutral">
              {events.length} event{events.length === 1 ? '' : 's'}
              {pendingCount > 0 ? ` · ${pendingCount} in queue` : ''}
            </span>
          </div>

          {events.length === 0 ? (
            <div className="mt-4 border-2 border-dashed border-ink/20 bg-mist p-4 text-[13px] leading-relaxed font-semibold text-ink/65">
              No events yet. Use “Send a test event” or wait for a real platform
              webhook once the backend ingestion is connected.
            </div>
          ) : (
            <ul className="mt-4 flex list-none flex-col divide-y divide-ink/10">
              {events.slice(0, 8).map((event) => {
                const trigger = event.trigger_id
                  ? liveTriggers.find((item) => item.id === event.trigger_id)
                  : undefined;
                return (
                  <LiveFeedItem
                    key={event.id}
                    event={event}
                    trigger={trigger}
                  />
                );
              })}
            </ul>
          )}

          <Link
            href="/dashboard/live-events"
            className="dash-btn dash-btn--secondary dash-btn--sm mt-4 w-full"
          >
            Open full event journal
            <DashIcon name="arrow-right" size={14} />
          </Link>
        </div>
      </section>
    </div>
  );
}

export const LiveFeed = memo(LiveFeedInner);
