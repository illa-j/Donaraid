'use client';

import Link from 'next/link';
import {
  PLATFORM_LABELS,
  channelLabel,
  overlaySourceUrl,
} from '../../../_lib/live';
import type { Character, LiveChannel, Overlay } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';
import { PlatformBadge } from '../../../_components/StatusBadge';
import { LiveIngestSetup } from './LiveIngestSetup';
import { LiveObsSource } from './LiveObsSource';

export function LiveOverlayPanel({
  overlays,
  selectedOverlay,
  characters,
  channels,
  onSelect,
}: {
  readonly overlays: readonly Overlay[];
  readonly selectedOverlay: Overlay | null;
  readonly characters: readonly Character[];
  readonly channels: readonly LiveChannel[];
  readonly onSelect: (overlayId: string) => void;
}) {
  if (overlays.length === 0) {
    return (
      <section className="dash-card p-5">
        <EmptyState
          icon="overlays"
          title="No overlays yet"
          description="Create an overlay on an active live channel, then copy its OBS browser source URL or send a test event."
          action={
            <Link
              href="/dashboard/overlays"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="plus" size={15} />
              Create overlay
            </Link>
          }
        />
      </section>
    );
  }

  const character = selectedOverlay
    ? characters.find((item) => item.id === selectedOverlay.character_id)
    : undefined;
  const channel = selectedOverlay
    ? channels.find((item) => item.id === selectedOverlay.channel_id)
    : undefined;
  const origin =
    typeof window !== 'undefined' ? window.location.origin : undefined;
  const url = selectedOverlay
    ? overlaySourceUrl(selectedOverlay.token, origin)
    : '';

  return (
    <section className="dash-card p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
            Connected overlay
          </p>
          <h2 className="mt-2 text-[18px] font-extrabold text-ink">
            Overlay in OBS
          </h2>
          <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
            Every active overlay bound to an active channel receives events
            whenever its browser source is open — there is no session to start
            or end.
          </p>
        </div>
        <Link
          href="/dashboard/overlays"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          <DashIcon name="overlays" size={14} />
          Manage overlays
        </Link>
      </div>

      {overlays.length > 1 ? (
        <div className="mt-4">
          <label htmlFor="live-overlay-select" className="dash-label">
            Overlay to inspect
          </label>
          <select
            id="live-overlay-select"
            className="dash-select max-w-[480px]"
            value={selectedOverlay?.id ?? ''}
            onChange={(event) => onSelect(event.target.value)}
          >
            {overlays.map((overlay) => {
              const itemCharacter = characters.find(
                (characterItem) => characterItem.id === overlay.character_id,
              );
              const itemChannel = channels.find(
                (channelItem) => channelItem.id === overlay.channel_id,
              );
              return (
                <option key={overlay.id} value={overlay.id}>
                  {itemCharacter?.name ?? 'Character'} ·{' '}
                  {itemChannel
                    ? `${PLATFORM_LABELS[itemChannel.platform]} · ${channelLabel(itemChannel)}`
                    : 'Channel unavailable'}
                  {overlay.is_active ? '' : ' (inactive)'}
                </option>
              );
            })}
          </select>
        </div>
      ) : null}

      {selectedOverlay ? (
        <>
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span
              className={
                selectedOverlay.is_active
                  ? 'dash-badge dash-badge--success'
                  : 'dash-badge dash-badge--neutral'
              }
            >
              {selectedOverlay.is_active ? 'Active' : 'Inactive'}
            </span>
            {channel ? <PlatformBadge platform={channel.platform} /> : null}
            <span className="text-[12px] font-bold text-ink/65">
              {character?.name ?? 'Character'} ·{' '}
              {channel ? channelLabel(channel) : 'Channel unavailable'}
            </span>
          </div>
          {!selectedOverlay.is_active ? (
            <p className="mt-3 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[13px] font-semibold text-[#92400e]">
              This overlay is inactive. Activate it on the overlay card before
              sending events.
            </p>
          ) : null}
          {channel && !channel.is_active ? (
            <p className="mt-3 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[13px] font-semibold text-[#92400e]">
              The bound channel is inactive. Activate it in Channels so events
              can be ingested.
            </p>
          ) : null}

          <LiveObsSource url={url} token={selectedOverlay.token} />
          <LiveIngestSetup />
        </>
      ) : null}
    </section>
  );
}
