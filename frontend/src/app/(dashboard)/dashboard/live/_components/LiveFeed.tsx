'use client';

import Link from 'next/link';
import { memo, useMemo } from 'react';
import { useLiveEvents } from '../../../_lib/selectors';
import { LiveFeedItem } from './LiveFeedItem';
import { DashIcon } from '../../../_components/DashIcon';

function LiveFeedInner({ overlayId }: { readonly overlayId?: string }) {
  const liveEvents = useLiveEvents();
  const events = useMemo(
    () =>
      liveEvents
        .filter((event) => !overlayId || event.overlay_id === overlayId)
        .sort(
          (a, b) =>
            b.occurred_at.localeCompare(a.occurred_at) ||
            b.id.localeCompare(a.id),
        ),
    [liveEvents, overlayId],
  );
  const latestQueued = events.find((event) => event.status === 'queued');
  const pendingCount = events.filter(
    (event) => event.status === 'received' || event.status === 'queued',
  ).length;

  return (
    <section className="dash-card overflow-hidden">
      <div className="on-dark border-b-2 border-ink bg-ink p-5 text-white">
        <p className="font-pixel text-[8px] tracking-[0.1em] text-mint uppercase">
          Realtime overlay queue
        </p>
        {latestQueued ? (
          <div className="mt-3">
            <p className="text-[12px] font-bold text-white/65">
              Latest queued event
            </p>
            <p className="mt-1.5 text-[17px] leading-snug font-extrabold text-white">
              {latestQueued.event_name} from{' '}
              {latestQueued.actor_display_name ??
                latestQueued.actor_username ??
                'unknown viewer'}
            </p>
            <p className="mt-1 text-[12px] font-semibold text-white/65">
              The overlay plays queued actions one at a time and acknowledges
              each after playback.
            </p>
          </div>
        ) : (
          <p className="mt-3 text-[14px] leading-relaxed font-semibold text-white/75">
            Waiting for events. Test an event or post to the ingest endpoint
            while the OBS overlay is open.
          </p>
        )}
      </div>
      <div className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[18px] font-extrabold text-ink">
            Recent live events
          </h2>
          <span className="dash-badge dash-badge--neutral">
            {events.length} event{events.length === 1 ? '' : 's'}
            {pendingCount > 0 ? ` · ${pendingCount} queued` : ''}
          </span>
        </div>

        {events.length === 0 ? (
          <div className="mt-4 border-2 border-dashed border-ink/20 bg-mist p-4 text-[13px] leading-relaxed font-semibold text-ink/65">
            No events yet. Use “Send a test event” or post an event with the
            overlay ingest token.
          </div>
        ) : (
          <ul className="mt-4 flex list-none flex-col divide-y divide-ink/10">
            {events.slice(0, 8).map((event) => (
              <LiveFeedItem key={event.id} event={event} />
            ))}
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
  );
}

export const LiveFeed = memo(LiveFeedInner);
