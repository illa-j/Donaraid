'use client';

import Link from 'next/link';
import { useState } from 'react';
import {
  useCharacters,
  useHydrated,
  useLiveChannels,
  useOverlays,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PageHeader } from '../../../_components/PageHeader';
import { LiveChannelsCard } from './LiveChannelsCard';
import { LiveExtensionCard } from './LiveExtensionCard';
import { LiveChecklist } from './LiveChecklist';
import { LiveFeed } from './LiveFeed';
import { LiveOverlayPanel } from './LiveOverlayPanel';
import { LiveStudioHelpCard } from './LiveStudioHelpCard';
import { TestEventPanel } from './TestEventPanel';

export function LiveStudioView() {
  const hydrated = useHydrated();
  const overlays = useOverlays();
  const channels = useLiveChannels();
  const characters = useCharacters();
  const [selectedOverlayId, setSelectedOverlayId] = useState<string | null>(
    null,
  );

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading live studio…
      </div>
    );
  }

  const selectedOverlay =
    overlays.find((overlay) => overlay.id === selectedOverlayId) ??
    overlays.find(
      (overlay) =>
        overlay.is_active &&
        channels.some(
          (channel) => channel.id === overlay.channel_id && channel.is_active,
        ),
    ) ??
    overlays[0] ??
    null;

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Live studio"
        description="Connected overlays and channels, OBS URL, ingest setup, test events and recent live activity. There is no session to start or end — an active overlay bound to an active channel receives events whenever its source is open."
        actions={
          <>
            <Link
              href="/dashboard/triggers"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="triggers" size={15} />
              Manage triggers
            </Link>
            <Link
              href="/dashboard/live-events"
              className="dash-btn dash-btn--secondary"
            >
              <DashIcon name="events" size={15} />
              Event journal
            </Link>
          </>
        }
      />
      <LiveStudioHelpCard />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
        <div className="flex min-w-0 flex-col gap-6">
          <LiveOverlayPanel
            overlays={overlays}
            selectedOverlay={selectedOverlay}
            characters={characters}
            channels={channels}
            onSelect={setSelectedOverlayId}
          />
          {selectedOverlay ? (
            <TestEventPanel
              key={selectedOverlay.id}
              overlay={selectedOverlay}
              idPrefix="live-test-event"
            />
          ) : null}
        </div>
        <div className="flex min-w-0 flex-col gap-6">
          <LiveExtensionCard
            overlays={overlays}
            channels={channels}
            characters={characters}
          />
          <LiveFeed overlayId={selectedOverlay?.id} />
          <LiveChannelsCard channels={channels} overlays={overlays} />
          <LiveChecklist />
        </div>
      </div>
    </div>
  );
}
