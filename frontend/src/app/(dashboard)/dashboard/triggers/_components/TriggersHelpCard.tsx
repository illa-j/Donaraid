import { HelpCard } from '../../../_components/HelpCard';

export function TriggersHelpCard() {
  return (
    <HelpCard title="What is a trigger and how to create one" className="mb-5">
      <p>
        <strong className="font-extrabold text-ink">Event</strong> — something
        that happened on your stream (a gift, follow, subscriber or membership);
        it is recorded in Live events.{' '}
        <strong className="font-extrabold text-ink">Trigger</strong> — a rule
        that decides what your character does: play an animation, say a line, or
        both. A <strong className="font-extrabold text-ink">reaction</strong>{' '}
        (the burst on the overlay — confetti, hearts, flash…) is configured
        separately in Overlays → Customize.
      </p>
      <ol className="mt-2 flex list-decimal flex-col gap-1 pl-5">
        <li>Choose the character that should perform.</li>
        <li>
          Choose the platform and event type: <em>Gift</em>,{' '}
          <em>Subscription</em> (free follow / subscriber) or{' '}
          <em>Paid subscription</em> (YouTube membership, TikTok paid sub).
        </li>
        <li>
          Enter the event key the platform sends, e.g. TikTok Rose →{' '}
          <code className="font-mono text-[12px]">rose</code>; TikTok follow →
          subscription with{' '}
          <code className="font-mono text-[12px]">default</code>; YouTube Super
          Thanks → <code className="font-mono text-[12px]">super_thanks</code>;
          YouTube membership →{' '}
          <code className="font-mono text-[12px]">tier_1</code>.
        </li>
        <li>Add at least one action: an animation, a line, or both.</li>
        <li>
          Save, then test it from Live studio → Send a test event (open the
          overlay preview in another tab to watch it play).
        </li>
      </ol>
      <p className="mt-2">
        <strong className="font-extrabold text-ink">Cooldown</strong> — how many
        seconds the same trigger is skipped after it plays (0 = no cooldown).{' '}
        <strong className="font-extrabold text-ink">Priority</strong> — orders
        triggers in the list (higher first); matching itself is unique per
        character, platform, event type and key.{' '}
        <strong className="font-extrabold text-ink">Enabled</strong> — disable a
        rule without deleting it.
      </p>
    </HelpCard>
  );
}
