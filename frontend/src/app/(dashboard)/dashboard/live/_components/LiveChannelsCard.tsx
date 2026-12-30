'use client';

import Link from 'next/link';
import { PLATFORM_LABELS, channelLabel } from '../../../_lib/live';
import type { LiveChannel, Overlay } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { PlatformBadge } from '../../../_components/StatusBadge';

export function LiveChannelsCard({
  channels,
  overlays,
}: {
  readonly channels: readonly LiveChannel[];
  readonly overlays: readonly Overlay[];
}) {
  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
            Connected channels
          </p>
          <h2 className="mt-2 text-[18px] font-extrabold text-ink">
            Live channels
          </h2>
        </div>
        <Link
          href="/dashboard/channels"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          <DashIcon name="channels" size={14} />
          Manage
        </Link>
      </div>
      {channels.length === 0 ? (
        <p className="mt-3 text-[13px] leading-relaxed font-semibold text-ink/65">
          No channels connected yet. Connect TikTok Live or YouTube to bind an
          overlay and receive events.
        </p>
      ) : (
        <ul className="mt-3 flex list-none flex-col gap-2">
          {channels.map((channel) => {
            const overlayCount = overlays.filter(
              (overlay) => overlay.channel_id === channel.id,
            ).length;
            return (
              <li
                key={channel.id}
                className="flex flex-wrap items-center gap-2 border-2 border-ink/10 bg-mist px-3 py-2"
              >
                <PlatformBadge platform={channel.platform} />
                <span className="min-w-0 text-[13px] font-extrabold break-words text-ink">
                  {channelLabel(channel)}
                </span>
                <span
                  className={
                    channel.is_active
                      ? 'dash-badge dash-badge--success ml-auto'
                      : 'dash-badge dash-badge--neutral ml-auto'
                  }
                >
                  {channel.is_active ? 'Active' : 'Inactive'}
                </span>
                <span className="w-full text-[11px] font-semibold text-ink/60 sm:w-auto">
                  {PLATFORM_LABELS[channel.platform]} · {overlayCount} overlay
                  {overlayCount === 1 ? '' : 's'}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
