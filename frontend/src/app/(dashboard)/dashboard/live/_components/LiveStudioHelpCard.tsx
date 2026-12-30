import { HelpCard } from '../../../_components/HelpCard';

export function LiveStudioHelpCard() {
  return (
    <HelpCard
      title="How overlays receive events without a session"
      className="mb-5"
    >
      <div className="grid gap-3 lg:grid-cols-2">
        <div>
          <p>
            <strong className="font-extrabold text-ink">Overlay</strong> — one
            OBS browser source bound to one live channel. Copy its URL into OBS
            or open the preview in another tab.{' '}
            <strong className="font-extrabold text-ink">Ingest token</strong> —
            authorises events posted to{' '}
            <code className="font-mono text-[12px]">/api/v1/live/ingest</code>;
            it is shown once when created or rotated.{' '}
            <strong className="font-extrabold text-ink">Trigger</strong> — a
            rule that turns a matching event into a queued animation and/or
            line.
          </p>
          <ol className="mt-2 flex list-decimal flex-col gap-1 pl-5">
            <li>
              Connect and activate a channel, then create an overlay bound to
              that active channel.
            </li>
            <li>
              Open the overlay preview (or paste its URL into OBS) so its
              WebSocket connection is live.
            </li>
            <li>
              Add at least one enabled trigger for the chosen character and
              platform, otherwise events are logged as ignored.
            </li>
            <li>
              Send a test event or post to the ingest endpoint and watch the
              overlay acknowledge each queued action.
            </li>
          </ol>
        </div>
        <div>
          <p>
            <strong className="font-extrabold text-ink">
              Test event fields:
            </strong>{' '}
            event type + key are matched against triggers. Quantity, coin value,
            amount and currency are stored in the journal and shown in the feed
            — they do not change which trigger matches. Event ID is an
            idempotency key per overlay: sending the same ID twice returns the
            existing event as a duplicate. Amount and currency must always be
            sent together.
          </p>
          <p className="mt-2">
            <strong className="font-extrabold text-ink">Statuses:</strong>{' '}
            received = accepted; queued = matched actions were queued; ignored =
            no enabled trigger matched; failed = the event could not be queued.
            Every matching trigger enqueues an action ordered by priority
            (highest first), then FIFO. Actions expire after their queue TTL (0
            = no expiry) if the overlay has not acknowledged them in time.
          </p>
        </div>
      </div>
    </HelpCard>
  );
}
