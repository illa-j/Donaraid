'use client';

import Link from 'next/link';
import { channelLabel } from '../../../_lib/live';
import {
  useCharacters,
  useLiveChannels,
  useLiveEvents,
  useLiveTriggers,
  useOverlays,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PlatformBadge } from '../../../_components/StatusBadge';

export function OverviewLiveCard() {
  const channels = useLiveChannels();
  const overlays = useOverlays();
  const triggers = useLiveTriggers();
  const events = useLiveEvents();
  const characters = useCharacters();
  const activeChannels = channels.filter((channel) => channel.is_active);
  const activeOverlays = overlays.filter(
    (overlay) =>
      overlay.is_active &&
      activeChannels.some((channel) => channel.id === overlay.channel_id),
  );
  const queuedGlobal = events.filter(
    (event) => event.status === 'received' || event.status === 'queued',
  ).length;
  const enabledTriggers = triggers.filter(
    (trigger) => trigger.is_enabled,
  ).length;
  const featured = activeOverlays[0];
  const featuredChannel = featured
    ? channels.find((channel) => channel.id === featured.channel_id)
    : undefined;
  const featuredCharacter = featured
    ? characters.find((character) => character.id === featured.character_id)
    : undefined;

  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-[18px] font-extrabold text-ink">Live studio</h2>
        <span
          className={
            activeOverlays.length > 0
              ? 'dash-badge dash-badge--success'
              : 'dash-badge dash-badge--neutral'
          }
        >
          {activeOverlays.length > 0 ? 'Overlay ready' : 'Setup needed'}
        </span>
      </div>
      {featured ? (
        <>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {featuredChannel ? (
              <PlatformBadge platform={featuredChannel.platform} />
            ) : null}
            <span className="text-[12px] font-bold text-ink/65">
              {featuredChannel
                ? channelLabel(featuredChannel)
                : 'Channel unavailable'}
            </span>
          </div>
          <p className="mt-2 text-[14px] font-extrabold break-words text-ink">
            {featuredCharacter?.name ?? 'Character'} · OBS overlay ready
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            {channels.length} channel{channels.length === 1 ? '' : 's'} ·{' '}
            {overlays.length} overlay{overlays.length === 1 ? '' : 's'} ·{' '}
            {enabledTriggers} enabled trigger
            {enabledTriggers === 1 ? '' : 's'}
          </p>
        </>
      ) : (
        <p className="mt-2 text-[13px] leading-relaxed text-ink/65">
          Bind an active overlay to an active channel to start receiving events.{' '}
          {channels.length} channel
          {channels.length === 1 ? '' : 's'} · {overlays.length} overlay
          {overlays.length === 1 ? '' : 's'} · {enabledTriggers} enabled trigger
          {enabledTriggers === 1 ? '' : 's'}.
        </p>
      )}
      <p className="mt-1 text-[12px] font-semibold text-ink/65">
        {events.length} event{events.length === 1 ? '' : 's'} in the journal
        {queuedGlobal > 0 ? ` · ${queuedGlobal} in queue` : ''}
      </p>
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
