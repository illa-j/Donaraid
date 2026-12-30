'use client';

import Link from 'next/link';
import { formatDate } from '../../../_lib/format';
import { useAnimations, useCharacters } from '../../../_lib/selectors';
import { CharacterModelPreview } from '../../../_components/CharacterModelPreview';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function OverviewCharactersSection() {
  const characters = useCharacters();
  const animations = useAnimations();
  const recentCharacters = [...characters]
    .sort((a, b) => b.updated_at.localeCompare(a.updated_at))
    .slice(0, 3);
  return (
    <section className="dash-card p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Your characters
          </h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Ready-made and generated 3D cast members.
          </p>
        </div>
        <Link
          href="/dashboard/characters"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          View all
          <DashIcon name="arrow-right" size={14} />
        </Link>
      </div>
      {recentCharacters.length === 0 ? (
        <EmptyState
          icon="characters"
          title="No characters yet"
          description="Generate your first 3D character from a photo and a short prompt."
          action={
            <Link
              href="/dashboard/characters/new"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="plus" size={15} />
              Create character
            </Link>
          }
        />
      ) : (
        <ul className="grid list-none gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {recentCharacters.map((character) => {
            const animationCount = animations.filter(
              (item) => item.character_id === character.id,
            ).length;
            return (
              <li key={character.id}>
                <Link
                  href={`/dashboard/characters/${character.id}`}
                  className="group flex h-full flex-col border-2 border-ink bg-white shadow-[3px_3px_0_#0b1324] transition-transform hover:-translate-y-0.5"
                >
                  <div className="relative aspect-[4/3] overflow-hidden border-b-2 border-ink bg-mist">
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
                          ? 'dash-badge dash-badge--success absolute top-2 right-2'
                          : 'dash-badge dash-badge--neutral absolute top-2 right-2'
                      }
                    >
                      {character.is_public ? 'Public' : 'Private'}
                    </span>
                  </div>
                  <div className="flex flex-1 flex-col p-3.5">
                    <h3 className="truncate text-[16px] font-extrabold text-ink">
                      {character.name}
                    </h3>
                    <p className="mt-1 text-[12px] font-semibold text-ink/65">
                      {animationCount} animation
                      {animationCount === 1 ? '' : 's'} · Updated{' '}
                      {formatDate(character.updated_at)}
                    </p>
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
