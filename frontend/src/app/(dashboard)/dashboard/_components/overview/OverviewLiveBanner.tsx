'use client';

import Link from 'next/link';
import { PLATFORM_LABELS, channelLabel } from '../../../_lib/live';
import { useLiveChannels, useOverlays } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

export function OverviewLiveBanner() {
  const overlays = useOverlays();
  const channels = useLiveChannels();
  const readyOverlays = overlays.filter(
    (overlay) =>
      overlay.is_active &&
      channels.some(
        (channel) => channel.id === overlay.channel_id && channel.is_active,
      ),
  );
  if (readyOverlays.length === 0) return null;
  const first = readyOverlays[0]!;
  const channel = channels.find((item) => item.id === first.channel_id);
  return (
    <div className="dash-card dash-card--dark on-dark mb-6 flex flex-wrap items-center gap-3 p-4">
      <span className="relative flex h-3 w-3 flex-none" aria-hidden="true">
        <span className="absolute inline-flex h-full w-full rounded-full bg-[#fb7185] opacity-75 motion-safe:animate-ping" />
        <span className="relative inline-flex h-3 w-3 rounded-full bg-[#fb7185]" />
      </span>
      <p className="min-w-0 text-[14px] font-extrabold break-words text-white">
        {readyOverlays.length} overlay{readyOverlays.length === 1 ? '' : 's'}{' '}
        ready for events
        {channel
          ? ` · ${PLATFORM_LABELS[channel.platform]} · ${channelLabel(channel)}`
          : ''}
      </p>
      <Link
        href="/dashboard/live"
        className="dash-btn dash-btn--mint dash-btn--sm ml-auto"
      >
        Open live studio
        <DashIcon name="arrow-right" size={14} />
      </Link>
    </div>
  );
}
