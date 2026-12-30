'use client';

import Link from 'next/link';
import { channelLabel } from '../../../_lib/live';
import {
  useCharacters,
  useLiveChannels,
  useLiveEvents,
  useLiveTriggers,
  useOverlays,
  useStreamSessions,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PlatformBadge } from '../../../_components/StatusBadge';

export function OverviewLiveCard() {
  const sessions = useStreamSessions();
  const channels = useLiveChannels();
  const overlays = useOverlays();
  const triggers = useLiveTriggers();
  const events = useLiveEvents();
  const characters = useCharacters();
  const activeSession =
    sessions.find((session) => session.status === 'live') ?? null;
  const activeSessionEvents = activeSession
    ? events.filter((event) => event.session_id === activeSession.id)
    : [];
  const activeSessionQueued = activeSessionEvents.filter(
    (event) => event.status === 'received' || event.status === 'queued',
  ).length;
  const queuedGlobal = events.filter(
    (event) => event.status === 'received' || event.status === 'queued',
  ).length;
  const channelName = (id: string) => {
    const channel = channels.find((item) => item.id === id);
    return channel ? channelLabel(channel) : 'Channel unavailable';
  };
  const enabledTriggers = triggers.filter(
    (trigger) => trigger.is_enabled,
  ).length;

  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-[18px] font-extrabold text-ink">Live studio</h2>
        <span
          className={
            activeSession
              ? 'dash-badge dash-badge--danger'
              : 'dash-badge dash-badge--neutral'
          }
        >
          {activeSession ? 'On air' : 'Offline'}
        </span>
      </div>
      {activeSession ? (
        <>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <PlatformBadge platform={activeSession.platform} />
            <span className="text-[12px] font-bold text-ink/65">
              {channelName(activeSession.channel_id)}
            </span>
          </div>
          <p className="mt-2 text-[14px] font-extrabold break-words text-ink">
            {activeSession.title || 'Live session'} ·{' '}
            {characters.find((item) => item.id === activeSession.character_id)
              ?.name ?? 'Character'}
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            {activeSessionEvents.length} event
            {activeSessionEvents.length === 1 ? '' : 's'} in this session
            {activeSessionQueued > 0
              ? ` · ${activeSessionQueued} in queue`
              : ''}
          </p>
        </>
      ) : (
        <>
          <p className="mt-2 text-[13px] leading-relaxed text-ink/65">
            {channels.length} channel{channels.length === 1 ? '' : 's'} ·{' '}
            {overlays.length} overlay{overlays.length === 1 ? '' : 's'} ·{' '}
            {enabledTriggers} enabled trigger
            {enabledTriggers === 1 ? '' : 's'}
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            {events.length} event{events.length === 1 ? '' : 's'} in the journal
            {queuedGlobal > 0 ? ` · ${queuedGlobal} in queue` : ''}
          </p>
        </>
      )}
      <div className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
        <Link
          href="/dashboard/live"
          className="dash-btn dash-btn--primary dash-btn--sm"
        >
          <DashIcon name="live" size={15} />
          Open live studio
        </Link>
        <Link
          href="/dashboard/live-events"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          <DashIcon name="events" size={15} />
          Live events
        </Link>
      </div>
    </section>
  );
}
