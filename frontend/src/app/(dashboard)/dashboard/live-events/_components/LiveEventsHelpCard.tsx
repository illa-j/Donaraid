import { HelpCard } from '../../../_components/HelpCard';
import { LiveEventStatusBadge } from '../../../_components/StatusBadge';

export function LiveEventsHelpCard() {
  return (
    <HelpCard title="How to read the event journal" className="mb-5">
      <p>
        This is the history of everything that happened on your streams.{' '}
        <strong className="font-extrabold text-ink">Event</strong> = a fact
        (gift / subscription / membership from a viewer).{' '}
        <strong className="font-extrabold text-ink">Trigger</strong> = the rule
        that matched it and chose the animation and line.{' '}
        <strong className="font-extrabold text-ink">Reaction</strong> = overlay
        burst effect, configured in Overlays → Customize. Use the filters to
        find a viewer, gift key, platform or processing result.
      </p>
      <ul className="mt-2 grid gap-1.5 sm:grid-cols-2">
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="received" />
          <span>Accepted and waiting to enter the overlay queue.</span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="queued" />
          <span>
            Currently playing on the overlay (animation + line + reaction).
          </span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="played" />
          <span>Playback finished successfully.</span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="ignored" />
          <span>
            No enabled trigger matched, or the matching trigger was on cooldown
            — logged but never played.
          </span>
        </li>
        <li className="flex items-start gap-2 sm:col-span-2">
          <LiveEventStatusBadge status="failed" />
          <span>
            Could not finish playback — the live session ended or the
            trigger/overlay was disabled while queued.
          </span>
        </li>
      </ul>
      <p className="mt-2">
        Duplicate platform event IDs within one session are ignored
        automatically (idempotency). The event journal is read-only history;
        change rules in Triggers and visuals in Overlays.
      </p>
    </HelpCard>
  );
}
