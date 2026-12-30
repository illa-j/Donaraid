'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import {
  animationClipLabel,
  resolveAnimationClip,
} from '@/app/overlay/_lib/animation-clips';
import { toApiErrorMessage } from '@/shared/api/client';
import { useDeleteAnimationMutation } from '../../../_lib/api/mutations';
import { formatDate, formatDuration } from '../../../_lib/format';
import { useAnimations, useCharacters } from '../../../_lib/selectors';
import { EmptyState } from '../../../_components/EmptyState';
import { InlineConfirm } from '../../../_components/InlineConfirm';

export function AnimationLibrary() {
  const animations = useAnimations();
  const characters = useCharacters();
  const deleteAnimation = useDeleteAnimationMutation();
  const [filterId, setFilterId] = useState('all');
  const [error, setError] = useState<string | null>(null);

  const handleDelete = async (id: string) => {
    setError(null);
    try {
      await deleteAnimation.mutateAsync(id);
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };
  const filtered = useMemo(
    () =>
      animations
        .filter((animation) =>
          filterId === 'all' ? true : animation.character_id === filterId,
        )
        .sort((a, b) => b.created_at.localeCompare(a.created_at)),
    [filterId, animations],
  );
  const characterName = (id: string) =>
    characters.find((character) => character.id === id)?.name ??
    'Deleted character';

  return (
    <section className="dash-card overflow-hidden">
      <div className="flex flex-col gap-3 border-b-2 border-ink p-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Animation library
          </h2>
          <p className="mt-1 max-w-[720px] text-[13px] leading-relaxed text-ink/60">
            {filtered.length} clip{filtered.length === 1 ? '' : 's'} shown. Each
            generated clip plays by its stored clip_name on the character GLB
            and is assigned to events in Triggers.
          </p>
        </div>
        <div className="sm:w-[220px]">
          <label htmlFor="animation-filter" className="dash-label">
            Filter by character
          </label>
          <select
            id="animation-filter"
            className="dash-select"
            value={filterId}
            onChange={(event) => setFilterId(event.target.value)}
          >
            <option value="all">All characters</option>
            {characters.map((character) => (
              <option key={character.id} value={character.id}>
                {character.name}
              </option>
            ))}
            {filterId !== 'all' &&
            !characters.some((item) => item.id === filterId) ? (
              <option value={filterId}>Deleted character</option>
            ) : null}
          </select>
        </div>
      </div>

      {error ? (
        <p
          role="alert"
          className="m-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}
      {animations.length === 0 ? (
        <div className="p-5">
          <EmptyState
            icon="animations"
            title="No animations yet"
            description="Generate an animation for one of your characters — it will appear in this library."
          />
        </div>
      ) : filtered.length === 0 ? (
        <div className="p-5">
          <EmptyState
            icon="animations"
            title="No clips for this character"
            description="Pick another filter or generate a new animation above."
            action={
              <button
                type="button"
                className="dash-btn dash-btn--secondary"
                onClick={() => setFilterId('all')}
              >
                Show all animations
              </button>
            }
          />
        </div>
      ) : (
        <ul className="flex list-none flex-col divide-y divide-ink/10">
          {filtered.map((animation) => {
            const exists = characters.some(
              (character) => character.id === animation.character_id,
            );
            const clip = resolveAnimationClip(animation);
            return (
              <li
                key={animation.id}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-[15px] font-extrabold text-ink">
                      {animation.name}
                    </h3>
                    {exists ? (
                      <Link
                        href={`/dashboard/characters/${animation.character_id}`}
                        className="dash-badge dash-badge--neutral underline-offset-2 hover:underline"
                      >
                        {characterName(animation.character_id)}
                      </Link>
                    ) : (
                      <span className="dash-badge dash-badge--neutral">
                        Deleted character
                      </span>
                    )}
                    {clip ? (
                      <span className="dash-badge dash-badge--active">
                        Clip: {animationClipLabel(clip)}
                      </span>
                    ) : null}
                    {animation.is_loop ? (
                      <span className="dash-badge dash-badge--neutral">
                        Loop
                      </span>
                    ) : null}
                  </div>
                  <p className="mt-1.5 max-w-[620px] text-[13px] leading-relaxed text-ink/60">
                    {animation.description ?? 'No description'}
                  </p>
                  <p className="mt-2 text-[11px] font-semibold text-ink/65">
                    {animation.clip_name ? (
                      <>
                        Clip name:{' '}
                        <code className="font-mono">{animation.clip_name}</code>{' '}
                        ·{' '}
                      </>
                    ) : null}
                    {formatDuration(animation.duration_ms)} · Created{' '}
                    {formatDate(animation.created_at)}
                  </p>
                </div>
                <div className="flex flex-shrink-0 items-center gap-2">
                  <InlineConfirm
                    label="Delete animation"
                    confirmLabel="Delete clip"
                    onConfirm={() => void handleDelete(animation.id)}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
