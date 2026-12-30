import { HelpCard } from '../../../_components/HelpCard';
import { LiveEventStatusBadge } from '../../../_components/StatusBadge';

export function LiveEventsHelpCard() {
  return (
    <HelpCard title="How to read the event journal" className="mb-5">
      <p>
        This is the history of everything ingested for your overlays.{' '}
        <strong className="font-extrabold text-ink">Event</strong> = a fact from
        a platform or ingest tool (gift, follow or paid follow) sent to one
        overlay. <strong className="font-extrabold text-ink">Trigger</strong> =
        a rule that matched it and queued its animation and/or line.{' '}
        <strong className="font-extrabold text-ink">Reaction</strong> = overlay
        burst effect, configured in Overlays → Customize. Use the filters to
        find an overlay, viewer, key, platform or processing result.
      </p>
      <ul className="mt-2 grid gap-1.5 sm:grid-cols-2">
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="received" />
          <span>Accepted and being processed.</span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="queued" />
          <span>
            At least one enabled trigger matched and queued an action for the
            overlay.
          </span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="ignored" />
          <span>
            No enabled trigger matched the event&apos;s character, platform,
            type and key — logged but nothing was queued.
          </span>
        </li>
        <li className="flex items-start gap-2">
          <LiveEventStatusBadge status="failed" />
          <span>
            The event could not be processed or queued for the overlay.
          </span>
        </li>
      </ul>
      <p className="mt-2">
        Every matching trigger enqueues an action ordered by priority (highest
        first), then FIFO. Queue TTL controls when an unacknowledged action
        expires (0 = no expiry). Duplicate event IDs are ignored per overlay
        (idempotency). The event journal is read-only history; change rules in
        Triggers and visuals in Overlays.
      </p>
    </HelpCard>
  );
}
