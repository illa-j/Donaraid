'use client';

import { memo } from 'react';
import { formatDuration } from '../../../../../_lib/format';
import type { Animation } from '../../../../../_lib/types';
import { EmptyState } from '../../../../../_components/EmptyState';
import { InlineConfirm } from '../../../../../_components/InlineConfirm';

function CharacterAnimationListInner({
  animations,
  onDelete,
}: {
  readonly animations: readonly Animation[];
  readonly onDelete: (animationId: string) => void;
}) {
  if (animations.length === 0) {
    return (
      <div className="mt-4">
        <EmptyState
          icon="animations"
          title="No animations yet"
          description="Generate the first clip below — try “Wave hello” or “Rocket launch”."
        />
      </div>
    );
  }
  return (
    <ul className="mt-4 flex list-none flex-col gap-2.5">
      {animations.map((animation) => (
        <li
          key={animation.id}
          className="flex flex-wrap items-center justify-between gap-3 border-2 border-ink/15 bg-mist p-3"
        >
          <div className="min-w-0">
            <p className="text-[14px] font-extrabold text-ink">
              {animation.name}
            </p>
            <p className="mt-1 text-[12px] leading-relaxed text-ink/60">
              {animation.description ?? 'No description'} ·{' '}
              {formatDuration(animation.duration_ms)}
              {animation.clip_name ? ` · clip ${animation.clip_name}` : ''}
              {animation.is_loop ? ' · loop' : ''}
            </p>
          </div>
          <InlineConfirm
            label="Delete"
            confirmLabel="Delete clip"
            onConfirm={() => onDelete(animation.id)}
          />
        </li>
      ))}
    </ul>
  );
}

export const CharacterAnimationList = memo(CharacterAnimationListInner);
