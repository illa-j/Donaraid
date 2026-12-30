'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import {
  useAnimations,
  useCharacters,
  useCollections,
} from '../../_lib/selectors';
import { DashIcon } from '../../_components/DashIcon';
import { EmptyState } from '../../_components/EmptyState';
import { PageHeader } from '../../_components/PageHeader';
import { CharacterCard } from './_components/CharacterCard';
import {
  CharacterFilters,
  type VisibilityFilter,
} from './_components/CharacterFilters';

export default function CharactersPage() {
  const characters = useCharacters();
  const animations = useAnimations();
  const collections = useCollections();
  const [query, setQuery] = useState('');
  const [visibility, setVisibility] = useState<VisibilityFilter>('all');

  const animationCounts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const animation of animations) {
      counts.set(
        animation.character_id,
        (counts.get(animation.character_id) ?? 0) + 1,
      );
    }
    return counts;
  }, [animations]);
  const collectionCounts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const collection of collections) {
      for (const characterId of collection.character_ids) {
        counts.set(characterId, (counts.get(characterId) ?? 0) + 1);
      }
    }
    return counts;
  }, [collections]);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return [...characters]
      .filter((character) => {
        if (visibility === 'public' && !character.is_public) return false;
        if (visibility === 'private' && character.is_public) return false;
        if (!needle) return true;
        return `${character.name} ${character.description ?? ''}`
          .toLowerCase()
          .includes(needle);
      })
      .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  }, [query, characters, visibility]);

  return (
    <div>
      <PageHeader
        title="Characters"
        description="Your 3D cast. Create new characters from a photo, edit their details and control what is public."
        actions={
          <Link
            href="/dashboard/characters/new"
            className="dash-btn dash-btn--primary"
          >
            <DashIcon name="plus" size={16} />
            New character
          </Link>
        }
      />
      <CharacterFilters
        query={query}
        visibility={visibility}
        shown={filtered.length}
        total={characters.length}
        onQueryChange={setQuery}
        onVisibilityChange={setVisibility}
      />
      {characters.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="characters"
            title="Your cast is empty"
            description="Upload a photo and describe the look — your first 3D character will appear here after generation."
            action={
              <Link
                href="/dashboard/characters/new"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="plus" size={15} />
                Create your first character
              </Link>
            }
          />
        </div>
      ) : filtered.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="characters"
            title="Nothing matches those filters"
            description="Try a different search term or reset the visibility filter."
            action={
              <button
                type="button"
                className="dash-btn dash-btn--secondary"
                onClick={() => {
                  setQuery('');
                  setVisibility('all');
                }}
              >
                Reset filters
              </button>
            }
          />
        </div>
      ) : (
        <ul className="grid list-none gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map((character) => (
            <li key={character.id}>
              <CharacterCard
                character={character}
                animationCount={animationCounts.get(character.id) ?? 0}
                collectionCount={collectionCounts.get(character.id) ?? 0}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
