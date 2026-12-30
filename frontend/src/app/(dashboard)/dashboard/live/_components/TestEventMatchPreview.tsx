'use client';

import Link from 'next/link';
import type { LiveEventType, LiveTrigger } from '../../../_lib/types';

export function TestEventMatchPreview({
  matchedTriggers,
  eventType,
  lookupKey,
}: {
  readonly matchedTriggers: readonly LiveTrigger[];
  readonly eventType: LiveEventType;
  readonly lookupKey: string;
}) {
  return (
    <div className="mt-4 border-2 border-dashed border-ink/25 bg-mist px-3 py-2.5 text-[13px] leading-relaxed">
      {matchedTriggers.length > 0 ? (
        <p className="font-semibold text-ink">
          <span className="font-extrabold">Match preview:</span>{' '}
          {matchedTriggers.length} trigger
          {matchedTriggers.length === 1 ? '' : 's'} will queue in priority
          order:{' '}
          {matchedTriggers
            .map(
              (trigger) =>
                `${trigger.event_name} (priority ${trigger.priority}, ${
                  trigger.queue_ttl_seconds === 0
                    ? 'no expiry'
                    : `TTL ${trigger.queue_ttl_seconds}s`
                })`,
            )
            .join(' → ')}
        </p>
      ) : (
        <p className="font-semibold text-ink/70">
          No enabled trigger matches{' '}
          <code className="font-mono text-[12px]">
            {eventType}:{lookupKey}
          </code>{' '}
          for this character and platform. Sending it will log an ignored event.{' '}
          <Link
            href="/dashboard/triggers"
            className="font-extrabold underline underline-offset-2"
          >
            Create a trigger
          </Link>
        </p>
      )}
    </div>
  );
}
