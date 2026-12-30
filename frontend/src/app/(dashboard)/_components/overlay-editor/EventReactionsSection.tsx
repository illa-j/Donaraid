'use client';

import { memo } from 'react';
import Link from 'next/link';
import {
  OVERLAY_EVENT_TYPES,
  type OverlayEventType,
  type OverlayReaction,
} from '@/app/overlay/_lib/scene-config';
import type { LiveTrigger } from '../../_lib/types';
import { EventTypeReactionRow } from './EventTypeReactionRow';
import { TriggerReactionRow } from './TriggerReactionRow';

function EventReactionsSectionInner({
  eventReactions,
  triggerReactions,
  updateEventReaction,
  updateTriggerReaction,
  characterTriggers,
  customTriggerCount,
}: {
  readonly eventReactions: Readonly<Record<OverlayEventType, OverlayReaction>>;
  readonly triggerReactions: Readonly<Record<string, OverlayReaction>>;
  readonly updateEventReaction: (
    type: OverlayEventType,
    reaction: OverlayReaction,
  ) => void;
  readonly updateTriggerReaction: (
    triggerId: string,
    reaction: OverlayReaction | null,
  ) => void;
  readonly characterTriggers: readonly LiveTrigger[];
  readonly customTriggerCount: number;
}) {
  return (
    <section
      aria-labelledby="overlay-events-heading"
      className="border-t-2 border-dashed border-ink/10 pt-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-events-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Event reactions
        </h3>
        <span className="dash-badge dash-badge--neutral">
          Playlists + per trigger
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> the
        visual burst played when a trigger fires. A reaction is visual only — it
        does not change the animation or line, those belong to the Trigger in
        Triggers. Pick one or more effects for each event type; several effects
        cycle or shuffle so repeated subscriptions never feel identical. Then
        override any individual gift, subscription or membership trigger below.
      </p>
      <div className="mt-3 flex flex-col gap-3">
        {OVERLAY_EVENT_TYPES.map((type) => (
          <EventTypeReactionRow
            key={type}
            type={type}
            reaction={eventReactions[type]}
            onChange={(next) => updateEventReaction(type, next)}
          />
        ))}
      </div>
      <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="text-[14px] font-extrabold text-ink">
            Per-trigger reactions
          </h4>
          <span className="dash-badge dash-badge--neutral">
            {customTriggerCount} custom · {characterTriggers.length} trigger
            {characterTriggers.length === 1 ? '' : 's'}
          </span>
        </div>
        <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
          Every gift, subscription or membership rule can have its own reaction
          playlist. Open a rule to edit it; custom overrides win over the
          event-type default.
        </p>
        {characterTriggers.length === 0 ? (
          <p className="mt-3 border-2 border-dashed border-ink/20 bg-mist p-3 text-[12px] leading-relaxed font-semibold text-ink/65">
            No triggers for this character yet.{' '}
            <Link
              href="/dashboard/triggers"
              className="font-extrabold text-ink underline underline-offset-2"
            >
              Create triggers
            </Link>{' '}
            to assign reactions to each gift or subscription.
          </p>
        ) : (
          <ul className="mt-3 flex list-none flex-col gap-2">
            {characterTriggers.map((trigger) => {
              const override = triggerReactions[trigger.id];
              const effective = override ?? eventReactions[trigger.event_type];
              return (
                <TriggerReactionRow
                  key={trigger.id}
                  trigger={trigger}
                  override={override}
                  effective={effective}
                  onChange={(next) => updateTriggerReaction(trigger.id, next)}
                />
              );
            })}
          </ul>
        )}
      </div>
    </section>
  );
}

export const EventReactionsSection = memo(EventReactionsSectionInner);
