'use client';

import Link from 'next/link';
import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useToggleCollectionCharacterMutation } from '../../../_lib/api/mutations';
import { formatNumber } from '../../../_lib/format';
import type { Character, Collection } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function CollectionCharacters({
  collection,
  characters,
}: {
  readonly collection: Collection;
  readonly characters: readonly Character[];
}) {
  const toggle = useToggleCollectionCharacterMutation();
  const [error, setError] = useState<string | null>(null);

  const handleToggle = async (characterId: string, nextChecked: boolean) => {
    setError(null);
    try {
      await toggle.mutateAsync({
        collectionId: collection.id,
        characterId,
        attach: nextChecked,
      });
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div className="mt-6 border-t-2 border-dashed border-ink/10 pt-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-[16px] font-extrabold text-ink">
            Characters in this collection
          </h3>
          <p className="mt-1 text-[12px] text-ink/65">
            Changes here are saved immediately.
          </p>
        </div>
        <span className="dash-badge dash-badge--neutral">
          {formatNumber(collection.character_ids.length)} selected
        </span>
      </div>

      {error ? (
        <p
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}

      {characters.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            icon="characters"
            title="No characters to add"
            description="Create a character first, then add it to this collection."
            action={
              <Link
                href="/dashboard/characters/new"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="plus" size={15} />
                New character
              </Link>
            }
          />
        </div>
      ) : (
        <ul className="mt-4 grid list-none gap-2 sm:grid-cols-2">
          {characters.map((character) => {
            const checked = collection.character_ids.includes(character.id);
            return (
              <li key={character.id}>
                <label className="flex cursor-pointer items-center gap-3 border-2 border-ink/15 bg-mist px-3 py-2.5">
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={(event) =>
                      void handleToggle(character.id, event.target.checked)
                    }
                    className="h-4 w-4 accent-[#0b1324]"
                  />
                  <span className="min-w-0">
                    <span className="block truncate text-[13px] font-extrabold text-ink">
                      {character.name}
                    </span>
                    <span className="mt-0.5 block text-[11px] font-semibold text-ink/65">
                      {character.is_public ? 'Public' : 'Private'}
                    </span>
                  </span>
                </label>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
