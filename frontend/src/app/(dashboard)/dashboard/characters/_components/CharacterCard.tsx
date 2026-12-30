'use client';

import { memo } from 'react';

import Link from 'next/link';
import { formatDate, formatNumber } from '../../../_lib/format';
import type { Character } from '../../../_lib/types';
import { CharacterModelPreview } from '../../../_components/CharacterModelPreview';
import { DashIcon } from '../../../_components/DashIcon';

function CharacterCardInner({
  character,
  animationCount,
  collectionCount,
}: {
  readonly character: Character;
  readonly animationCount: number;
  readonly collectionCount: number;
}) {
  return (
    <article className="dash-card flex h-full flex-col overflow-hidden">
      <Link
        href={`/dashboard/characters/${character.id}`}
        className="relative block aspect-[4/3] overflow-hidden border-b-2 border-ink bg-mist"
      >
        <CharacterModelPreview
          name={character.name}
          modelUrl={character.model_url}
          previewUrl={character.preview_url}
          variant="card"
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
      </Link>
      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-[18px] leading-tight font-extrabold text-ink">
            <Link
              href={`/dashboard/characters/${character.id}`}
              className="underline-offset-4 hover:underline"
            >
              {character.name}
            </Link>
          </h2>
        </div>
        <p className="mt-2 line-clamp-2 text-[13px] leading-relaxed text-ink/60">
          {character.description ??
            'No description yet — open the character to add one.'}
        </p>
        <dl className="mt-4 grid grid-cols-2 gap-2 border-t-2 border-dashed border-ink/10 pt-3 text-[12px]">
          <div>
            <dt className="font-bold text-ink/65">Animations</dt>
            <dd className="mt-0.5 font-extrabold text-ink">
              {formatNumber(animationCount)}
            </dd>
          </div>
          <div>
            <dt className="font-bold text-ink/65">Collections</dt>
            <dd className="mt-0.5 font-extrabold text-ink">
              {formatNumber(collectionCount)}
            </dd>
          </div>
        </dl>
        <div className="mt-4 flex items-center justify-between gap-2 border-t border-ink/10 pt-3">
          <span className="text-[11px] font-semibold text-ink/65">
            Updated {formatDate(character.updated_at)}
          </span>
          <Link
            href={`/dashboard/characters/${character.id}`}
            className="dash-btn dash-btn--secondary dash-btn--sm"
          >
            Open
            <DashIcon name="arrow-right" size={14} />
          </Link>
        </div>
      </div>
    </article>
  );
}

export const CharacterCard = memo(CharacterCardInner);
