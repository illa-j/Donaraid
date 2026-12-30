'use client';

import { formatDate, formatNumber } from '../../../../_lib/format';
import { useAnimations } from '../../../../_lib/selectors';
import type { Character } from '../../../../_lib/types';
import { CharacterModelPreview } from '../../../../_components/CharacterModelPreview';

export function CharacterMediaCard({
  character,
}: {
  readonly character: Character;
}) {
  const animations = useAnimations();
  const animationCount = animations.filter(
    (animation) => animation.character_id === character.id,
  ).length;

  return (
    <section className="dash-card overflow-hidden">
      <div className="relative aspect-[4/3] overflow-hidden border-b-2 border-ink bg-mist">
        <CharacterModelPreview
          name={character.name}
          modelUrl={character.model_url}
          previewUrl={character.preview_url}
          variant="studio"
          eager
          greet
          priority
          className="h-full w-full"
        />
        <span
          className={
            character.is_public
              ? 'dash-badge dash-badge--success absolute top-3 right-3'
              : 'dash-badge dash-badge--neutral absolute top-3 right-3'
          }
        >
          {character.is_public ? 'Public' : 'Private'}
        </span>
      </div>
      <dl className="grid gap-3 p-4 text-[12px] sm:grid-cols-2">
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.06em] text-ink/65 uppercase">
            Model URL
          </dt>
          <dd className="mt-1 truncate font-mono text-[11px] text-ink/70">
            {character.model_url}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.06em] text-ink/65 uppercase">
            Created
          </dt>
          <dd className="mt-1 font-semibold text-ink/70">
            {formatDate(character.created_at)}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.06em] text-ink/65 uppercase">
            Updated
          </dt>
          <dd className="mt-1 font-semibold text-ink/70">
            {formatDate(character.updated_at)}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.06em] text-ink/65 uppercase">
            Animations
          </dt>
          <dd className="mt-1 font-semibold text-ink/70">
            {formatNumber(animationCount)}
          </dd>
        </div>
      </dl>
    </section>
  );
}
