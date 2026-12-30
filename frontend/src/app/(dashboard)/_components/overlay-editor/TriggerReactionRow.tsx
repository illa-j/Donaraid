'use client';

import {
  EVENT_TYPE_LABELS,
  reactionSummary,
  type OverlayReaction,
} from '@/app/overlay/_lib/scene-config';
import type { LiveTrigger } from '../../_lib/types';
import { EventTypeBadge, PlatformBadge } from '../StatusBadge';
import { cx } from '@/shared/lib/cx';
import { ReactionPicker } from './ReactionPicker';

export function TriggerReactionRow({
  trigger,
  override,
  effective,
  onChange,
}: {
  readonly trigger: LiveTrigger;
  readonly override: OverlayReaction | undefined;
  readonly effective: OverlayReaction;
  readonly onChange: (reaction: OverlayReaction | null) => void;
}) {
  const isCustom = Boolean(override);
  return (
    <li>
      <details
        className="border-2 border-ink/15 bg-white"
        data-trigger-reaction={trigger.id}
      >
        <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2.5">
          <span className="min-w-0 flex-1">
            <span className="block text-[13px] font-extrabold break-words text-ink">
              {trigger.event_name}{' '}
              <code className="font-mono text-[11px] font-semibold text-ink/65">
                {trigger.event_key}
              </code>
            </span>
            <span className="mt-1 flex flex-wrap items-center gap-1.5">
              <PlatformBadge platform={trigger.platform} />
              <EventTypeBadge eventType={trigger.event_type} />
              <span className="text-[11px] font-semibold text-ink/65">
                {reactionSummary(effective)}
              </span>
            </span>
          </span>
          <span
            className={cx(
              'dash-badge',
              isCustom ? 'dash-badge--active' : 'dash-badge--neutral',
            )}
          >
            {isCustom ? 'Custom' : 'Default'}
          </span>
        </summary>
        <div className="border-t-2 border-dashed border-ink/10 p-3">
          <p className="mb-2 text-[11px] font-semibold text-ink/65">
            Effective reaction: {reactionSummary(effective)}
          </p>
          <ReactionPicker
            idPrefix={`trigger-${trigger.id}`}
            reaction={effective}
            onChange={(next) => onChange(next)}
          />
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {isCustom ? (
              <button
                type="button"
                className="dash-btn dash-btn--secondary dash-btn--sm"
                onClick={() => onChange(null)}
              >
                Use {EVENT_TYPE_LABELS[trigger.event_type].toLowerCase()}{' '}
                default
              </button>
            ) : (
              <p className="text-[12px] leading-relaxed font-medium text-ink/60">
                Editing creates a custom override for this trigger only. It
                starts from the event-type default above — toggle effects to
                adjust it.
              </p>
            )}
          </div>
        </div>
      </details>
    </li>
  );
}
