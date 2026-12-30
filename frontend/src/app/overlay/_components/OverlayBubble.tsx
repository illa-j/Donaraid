'use client';

import type {
  Animation,
  LiveEvent,
  LiveTrigger,
} from '../../(dashboard)/_lib/types';

export function OverlayBubble({
  queued,
  trigger,
  animation,
}: {
  readonly queued: LiveEvent;
  readonly trigger: LiveTrigger | undefined;
  readonly animation: Animation | undefined;
}) {
  return (
    <div key={queued.id} className="obs-bubble-wrap" aria-live="polite">
      {trigger?.line ? (
        <div className="obs-bubble">
          <p className="obs-bubble__meta">
            {queued.event_name} ·{' '}
            {queued.actor_display_name ?? queued.actor_username}
          </p>
          <p className="obs-bubble__line">{trigger.line}</p>
          {animation ? (
            <p className="obs-bubble__animation">
              Plays animation: {animation.name}
            </p>
          ) : null}
        </div>
      ) : (
        <div className="obs-chip">
          {animation
            ? `Plays animation: ${animation.name}`
            : 'Trigger has no line or animation'}
        </div>
      )}
    </div>
  );
}
