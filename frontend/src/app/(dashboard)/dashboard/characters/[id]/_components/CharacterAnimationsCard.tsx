'use client';

import Link from 'next/link';
import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useDeleteAnimationMutation } from '../../../../_lib/api/mutations';
import { useAnimations, useGenerations } from '../../../../_lib/selectors';
import type { Character } from '../../../../_lib/types';
import { DashIcon } from '../../../../_components/DashIcon';
import { AnimationGeneratorInlineForm } from './character-animations/AnimationGeneratorInlineForm';
import { CharacterAnimationList } from './character-animations/CharacterAnimationList';
import { CharacterGenerationJobs } from './character-animations/CharacterGenerationJobs';

export function CharacterAnimationsCard({
  character,
}: {
  readonly character: Character;
}) {
  const allAnimations = useAnimations();
  const generations = useGenerations();
  const deleteAnimation = useDeleteAnimationMutation();
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const animations = allAnimations.filter(
    (item) => item.character_id === character.id,
  );
  const jobs = generations
    .filter((item) => item.character_id === character.id)
    .slice(0, 3);

  const handleDelete = async (animationId: string) => {
    setDeleteError(null);
    try {
      await deleteAnimation.mutateAsync(animationId);
    } catch (cause) {
      setDeleteError(toApiErrorMessage(cause));
    }
  };

  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">Animations</h2>
          <p className="mt-1 text-[13px] text-ink/60">
            {animations.length} animation
            {animations.length === 1 ? '' : 's'} linked to {character.name}.
          </p>
        </div>
        <Link
          href="/dashboard/animations"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          Library
          <DashIcon name="arrow-right" size={14} />
        </Link>
      </div>
      {deleteError ? (
        <p
          role="alert"
          className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {deleteError}
        </p>
      ) : null}
      <CharacterAnimationList
        animations={animations}
        onDelete={(id) => void handleDelete(id)}
      />
      <AnimationGeneratorInlineForm characterId={character.id} />
      <CharacterGenerationJobs jobs={jobs} />
    </section>
  );
}
