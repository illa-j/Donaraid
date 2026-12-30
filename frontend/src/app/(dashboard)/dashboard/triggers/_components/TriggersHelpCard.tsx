import { HelpCard } from '../../../_components/HelpCard';

export function TriggersHelpCard() {
  return (
    <HelpCard title="What is a trigger and how to create one" className="mb-5">
      <p>
        <strong className="font-extrabold text-ink">Event</strong> — something
        that happened on your stream (a gift, follow or paid follow); it is
        recorded in Live events.{' '}
        <strong className="font-extrabold text-ink">Trigger</strong> — a rule
        that decides what your character does: play an animation, say a line, or
        both. A <strong className="font-extrabold text-ink">reaction</strong>{' '}
        (the burst on the overlay — confetti, hearts, flash…) is configured
        separately in Overlays → Customize.
      </p>
      <ol className="mt-2 flex list-decimal flex-col gap-1 pl-5">
        <li>Choose the character that should perform.</li>
        <li>
          Choose the platform and event type: <em>Gift</em>, <em>Follow</em>{' '}
          (free follow / subscriber) or <em>Paid follow</em> (paid membership /
          paid follow).
        </li>
        <li>
          Enter the event key the platform or ingest tool sends, e.g. TikTok
          Rose → <code className="font-mono text-[12px]">rose</code>; follow →{' '}
          <code className="font-mono text-[12px]">follow</code>; YouTube Super
          Thanks → <code className="font-mono text-[12px]">super_thanks</code>;
          YouTube paid follow →{' '}
          <code className="font-mono text-[12px]">tier_1</code>.
        </li>
        <li>Add at least one action: an animation, a line, or both.</li>
        <li>
          Save, then test it from Live studio or the overlay card → Send a test
          event (open the overlay preview in another tab to watch actions play).
        </li>
      </ol>
      <p className="mt-2">
        <strong className="font-extrabold text-ink">Queue TTL</strong> — how
        long a queued action waits before expiring; default 60 seconds, 0 = no
        expiry. <strong className="font-extrabold text-ink">Priority</strong> —
        all matching triggers run sequentially by priority (highest first), then
        FIFO; the overlay plays one action at a time and acknowledges each after
        playback. <strong className="font-extrabold text-ink">Enabled</strong> —
        disable a rule without deleting it.
      </p>
    </HelpCard>
  );
}
