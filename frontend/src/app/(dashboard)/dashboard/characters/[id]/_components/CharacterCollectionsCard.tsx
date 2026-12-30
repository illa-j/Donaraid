'use client';

import Link from 'next/link';
import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useToggleCollectionCharacterMutation } from '../../../../_lib/api/mutations';
import { useCollections } from '../../../../_lib/selectors';
import type { Character } from '../../../../_lib/types';
import { DashIcon } from '../../../../_components/DashIcon';

export function CharacterCollectionsCard({
  character,
}: {
  readonly character: Character;
}) {
  const collections = useCollections();
  const toggle = useToggleCollectionCharacterMutation();
  const [error, setError] = useState<string | null>(null);

  const handleToggle = async (collectionId: string, nextChecked: boolean) => {
    setError(null);
    try {
      await toggle.mutateAsync({
        collectionId,
        characterId: character.id,
        attach: nextChecked,
      });
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">Collections</h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Toggle which collections include this character.
          </p>
        </div>
        <Link
          href="/dashboard/collections"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          Manage
          <DashIcon name="arrow-right" size={14} />
        </Link>
      </div>
      {error ? (
        <p
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}
      {collections.length === 0 ? (
        <p className="mt-4 text-[13px] leading-relaxed text-ink/60">
          No collections yet.{' '}
          <Link
            href="/dashboard/collections"
            className="font-extrabold text-ink underline decoration-2 underline-offset-4"
          >
            Create a collection
          </Link>{' '}
          to group characters for different shows.
        </p>
      ) : (
        <ul className="mt-4 flex list-none flex-col gap-2">
          {collections.map((collection) => {
            const checked = collection.character_ids.includes(character.id);
            return (
              <li key={collection.id}>
                <label className="flex cursor-pointer items-center gap-3 border-2 border-ink/15 bg-mist px-3 py-2.5">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={(event) =>
                      void handleToggle(collection.id, event.target.checked)
                    }
                    className="h-4 w-4 accent-[#0b1324]"
                  />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-[13px] font-extrabold text-ink">
                      {collection.name}
                    </span>
                    <span className="mt-0.5 block text-[11px] font-semibold text-ink/65">
                      {collection.character_ids.length} character
                      {collection.character_ids.length === 1 ? '' : 's'} ·{' '}
                      {collection.is_public ? 'Public' : 'Private'}
                    </span>
                  </span>
                </label>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
