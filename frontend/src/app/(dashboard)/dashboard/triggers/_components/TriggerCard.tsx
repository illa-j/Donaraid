'use client';

import Link from 'next/link';
import { memo } from 'react';
import {
  animationClipLabel,
  resolveAnimationClip,
} from '@/app/overlay/_lib/animation-clips';
import { formatDate } from '../../../_lib/format';
import type { LiveTrigger } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import {
  EventTypeBadge,
  PlatformBadge,
} from '../../../_components/StatusBadge';

function TriggerCardInner({
  trigger,
  characterName,
  animationName,
  mappedClip,
  isEditing,
  onToggle,
  onEdit,
  onDelete,
}: {
  readonly trigger: LiveTrigger;
  readonly characterName: string;
  readonly animationName: string | null;
  readonly mappedClip: ReturnType<typeof resolveAnimationClip>;
  readonly isEditing: boolean;
  readonly onToggle: (trigger: LiveTrigger) => void;
  readonly onEdit: (trigger: LiveTrigger) => void;
  readonly onDelete: (trigger: LiveTrigger) => void;
}) {
  return (
    <article className="dash-card p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <PlatformBadge platform={trigger.platform} />
        <EventTypeBadge eventType={trigger.event_type} />
        <span className="dash-badge dash-badge--neutral">
          Priority {trigger.priority}
        </span>
        <span
          className={
            trigger.is_enabled
              ? 'dash-badge dash-badge--success'
              : 'dash-badge dash-badge--neutral'
          }
        >
          {trigger.is_enabled ? 'Enabled' : 'Disabled'}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap items-baseline gap-x-2 gap-y-1">
        <h3 className="text-[17px] font-extrabold break-words text-ink">
          {trigger.event_name}
        </h3>
        <code className="border border-ink/20 bg-mist px-1.5 py-0.5 font-mono text-[11px] font-semibold text-ink/75">
          {trigger.event_key}
        </code>
      </div>
      <p className="mt-1 text-[13px] font-semibold text-ink/65">
        Character:{' '}
        <Link
          href={`/dashboard/characters/${trigger.character_id}`}
          className="underline decoration-2 underline-offset-2 hover:decoration-[#0891b2]"
        >
          {characterName}
        </Link>
      </p>
      <dl className="mt-3 grid gap-2 text-[13px] sm:grid-cols-2">
        <div className="border-2 border-ink/10 bg-mist px-3 py-2">
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Animation
          </dt>
          <dd className="mt-1 font-bold break-words text-ink">
            {animationName ?? 'No animation'}
            {mappedClip ? (
              <span className="mt-0.5 block text-[11px] font-semibold text-ink/65">
                3D clip: {animationClipLabel(mappedClip)}
              </span>
            ) : null}
          </dd>
        </div>
        <div className="border-2 border-ink/10 bg-mist px-3 py-2">
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Cooldown
          </dt>
          <dd className="mt-1 font-bold text-ink">
            {trigger.cooldown_seconds === 0
              ? 'No cooldown'
              : `${trigger.cooldown_seconds}s between plays`}
          </dd>
        </div>
      </dl>
      <div className="mt-3">
        <p className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
          Line
        </p>
        {trigger.line ? (
          <p className="mt-1.5 border-l-4 border-mint bg-mist px-3 py-2 text-[13px] leading-relaxed font-semibold break-words text-ink">
            “{trigger.line}”
          </p>
        ) : (
          <p className="mt-1.5 text-[13px] font-medium text-ink/60">
            No line — plays the animation only.
          </p>
        )}
      </div>
      <p className="mt-3 text-[11px] font-medium text-ink/60">
        Updated {formatDate(trigger.updated_at)}
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-2 border-t-2 border-dashed border-ink/10 pt-4">
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          onClick={() => onToggle(trigger)}
        >
          {trigger.is_enabled ? 'Disable' : 'Enable'}
        </button>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          aria-pressed={isEditing}
          onClick={() => onEdit(trigger)}
        >
          <DashIcon name="edit" size={14} />
          {isEditing ? 'Close editor' : 'Edit'}
        </button>
        <span className="ml-auto">
          <InlineConfirm
            label="Delete"
            confirmLabel="Delete trigger"
            onConfirm={() => onDelete(trigger)}
          />
        </span>
      </div>
    </article>
  );
}

export const TriggerCard = memo(TriggerCardInner);
