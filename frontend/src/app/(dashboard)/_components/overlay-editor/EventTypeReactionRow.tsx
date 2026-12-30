'use client';

import {
  EVENT_TYPE_LABELS,
  reactionSummary,
  type OverlayEventType,
  type OverlayReaction,
} from '@/app/overlay/_lib/scene-config';
import { ReactionPicker } from './ReactionPicker';

export function EventTypeReactionRow({
  type,
  reaction,
  onChange,
}: {
  readonly type: OverlayEventType;
  readonly reaction: OverlayReaction;
  readonly onChange: (reaction: OverlayReaction) => void;
}) {
  return (
    <div className="border-2 border-ink/15 bg-mist p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-[13px] font-extrabold text-ink">
          {EVENT_TYPE_LABELS[type]} default
        </h4>
        <span className="dash-badge dash-badge--neutral dash-badge--wrap">
          {reactionSummary(reaction)}
        </span>
      </div>
      <p className="mt-1 text-[12px] leading-relaxed font-medium text-ink/65">
        Used when a trigger has no custom override.
      </p>
      <div className="mt-2.5">
        <ReactionPicker
          idPrefix={`event-${type}`}
          reaction={reaction}
          onChange={onChange}
        />
      </div>
    </div>
  );
}
