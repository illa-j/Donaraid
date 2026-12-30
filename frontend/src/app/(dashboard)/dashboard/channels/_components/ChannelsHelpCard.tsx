import { HelpCard } from '../../../_components/HelpCard';

export function ChannelsHelpCard() {
  return (
    <HelpCard title="What is a live channel?" className="mb-5">
      <p>
        A channel is the TikTok Live or YouTube account where your character
        hosts streams. Events from that account are matched to your characters
        using its external channel ID, so no two accounts can share the same
        platform + ID.
      </p>
      <div className="mt-2 grid gap-2 sm:grid-cols-2">
        <p>
          <strong className="font-extrabold text-ink">
            External channel ID
          </strong>{' '}
          — the platform&apos;s unique ID for the channel (for example{' '}
          <code className="font-mono text-[12px]">tt_123456</code> or{' '}
          <code className="font-mono text-[12px]">UCxxxxxxxx</code>). Required.
        </p>
        <p>
          <strong className="font-extrabold text-ink">
            Display name / handle / avatar URL
          </strong>{' '}
          — optional labels shown in this dashboard so you can recognise the
          channel; avatar must be an https:// image.
        </p>
      </div>
      <p className="mt-2">
        <strong className="font-extrabold text-ink">Active</strong> means the
        channel can be bound to an overlay and receive events from it. Inactive
        channels stay saved, but overlays bound to them cannot ingest events
        until the channel is activated again.
      </p>
      <p className="mt-2">
        <strong className="font-extrabold text-ink">How to start:</strong> 1)
        connect and activate the channel here → 2) create an overlay bound to it
        and customize its scene → 3) add triggers for your character → 4) open
        the overlay or copy its OBS URL and send a test event from Live studio
        or the ingest API.
      </p>
    </HelpCard>
  );
}
