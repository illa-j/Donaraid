'use client';

import Link from 'next/link';
import { PLATFORM_LABELS, channelLabel } from '../../../_lib/live';
import { useLiveChannels, useStreamSessions } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

export function OverviewLiveBanner() {
  const sessions = useStreamSessions();
  const channels = useLiveChannels();
  const activeSession =
    sessions.find((session) => session.status === 'live') ?? null;
  if (!activeSession) return null;
  const activeChannel = channels.find(
    (channel) => channel.id === activeSession.channel_id,
  );
  return (
    <div className="dash-card dash-card--dark on-dark mb-6 flex flex-wrap items-center gap-3 p-4">
      <span className="relative flex h-3 w-3 flex-none" aria-hidden="true">
        <span className="absolute inline-flex h-full w-full rounded-full bg-[#fb7185] opacity-75 motion-safe:animate-ping" />
        <span className="relative inline-flex h-3 w-3 rounded-full bg-[#fb7185]" />
      </span>
      <p className="min-w-0 text-[14px] font-extrabold break-words text-white">
        You are live on {PLATFORM_LABELS[activeSession.platform]}
        {activeChannel ? ` · ${channelLabel(activeChannel)}` : ''}
        {activeSession.title ? ` — ${activeSession.title}` : ''}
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
