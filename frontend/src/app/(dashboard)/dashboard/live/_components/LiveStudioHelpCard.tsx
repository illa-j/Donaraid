import { HelpCard } from '../../../_components/HelpCard';

export function LiveStudioHelpCard() {
  return (
    <HelpCard
      title="How to test your overlay and read the feed"
      className="mb-5"
    >
      <div className="grid gap-3 lg:grid-cols-2">
        <div>
          <p>
            <strong className="font-extrabold text-ink">Event</strong> — what
            happened on the platform (gift, subscription, membership).{' '}
            <strong className="font-extrabold text-ink">Trigger</strong> — the
            rule that matches the event and picks the animation + line.{' '}
            <strong className="font-extrabold text-ink">Reaction</strong> — the
            burst effect on the overlay. Live studio lets you run a session and
            simulate platform events without waiting for a real stream.
          </p>
          <ol className="mt-2 flex list-decimal flex-col gap-1 pl-5">
            <li>
              Pick an active channel and overlay and press Start live session.
            </li>
            <li>
              Open the overlay preview in a second tab (link in the On air card)
              and paste the same URL into OBS if you use it.
            </li>
            <li>
              Add at least one trigger for the chosen character and platform,
              otherwise events are logged as ignored.
            </li>
            <li>
              Send a preset or custom test event and watch it move through{' '}
              <code className="font-mono text-[12px]">
                received → queued → played
              </code>
              .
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
            — they do not change which trigger matches. External event ID is an
            idempotency key: sending the same ID twice in one session ignores
            the duplicate. The match preview under the form shows which rule
            will fire before you send.
          </p>
          <p className="mt-2">
            <strong className="font-extrabold text-ink">Statuses:</strong>{' '}
            received = accepted and waiting in queue; queued = playing on the
            overlay now; played = finished; ignored = no enabled trigger matched
            or it was on cooldown; failed = the session ended or the
            trigger/overlay was disabled before playback. Ending a session fails
            anything still queued.
          </p>
        </div>
      </div>
    </HelpCard>
  );
}
