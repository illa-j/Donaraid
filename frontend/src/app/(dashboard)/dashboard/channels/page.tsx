'use client';

import { useState } from 'react';
import { useHydrated, useLiveChannels } from '../../_lib/selectors';
import { EmptyState } from '../../_components/EmptyState';
import { PageHeader } from '../../_components/PageHeader';
import { ChannelCard } from './_components/ChannelCard';
import { ChannelsHelpCard } from './_components/ChannelsHelpCard';
import { ConnectChannelForm } from './_components/ConnectChannelForm';

export default function ChannelsPage() {
  const hydrated = useHydrated();
  const channels = useLiveChannels();
  const [notice, setNotice] = useState<string | null>(null);

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading channels…
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Channels"
        description="Connect the TikTok Live and YouTube channels where your Donaraid character will host streams. Inactive channels stay saved but cannot receive events until activated."
      />
      {notice ? (
        <p
          role="status"
          className="mb-5 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2.5 text-[13px] font-semibold text-[#065f46]"
        >
          {notice}
        </p>
      ) : null}
      <ChannelsHelpCard />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
        <section>
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-[18px] font-extrabold text-ink">
              Connected channels
            </h2>
            <span className="dash-badge dash-badge--neutral">
              {channels.length} total
            </span>
          </div>
          {channels.length === 0 ? (
            <div className="dash-card p-5">
              <EmptyState
                icon="channels"
                title="No channels connected"
                description="Add a TikTok Live or YouTube channel on the right to start accepting live events."
              />
            </div>
          ) : (
            <ul className="flex list-none flex-col gap-4">
              {channels.map((channel) => (
                <li key={channel.id}>
                  <ChannelCard channel={channel} />
                </li>
              ))}
            </ul>
          )}
        </section>
        <ConnectChannelForm
          onNotice={setNotice}
          onClearNotice={() => setNotice(null)}
        />
      </div>
    </div>
  );
}
