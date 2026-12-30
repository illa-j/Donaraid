'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useDeleteCharacterMutation } from '../../../_lib/api/mutations';
import { useCharacterById, useHydrated } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { PageHeader } from '../../../_components/PageHeader';
import { CharacterAnimationsCard } from './_components/CharacterAnimationsCard';
import { CharacterCollectionsCard } from './_components/CharacterCollectionsCard';
import { CharacterMediaCard } from './_components/CharacterMediaCard';
import { CharacterProfileForm } from './_components/CharacterProfileForm';
import { CharacterNotFound } from './_components/CharacterNotFound';

export function CharacterDetailView({ id }: { readonly id: string }) {
  const hydrated = useHydrated();
  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading character…
      </div>
    );
  }
  return <CharacterDetail key={id} id={id} />;
}

function CharacterDetail({ id }: { readonly id: string }) {
  const router = useRouter();
  const character = useCharacterById(id);
  const deleteCharacter = useDeleteCharacterMutation();
  const [error, setError] = useState<string | null>(null);
  if (!character) return <CharacterNotFound />;

  const handleDelete = async () => {
    setError(null);
    try {
      await deleteCharacter.mutateAsync(character.id);
      router.push('/dashboard/characters');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <div className="mb-4">
        <Link
          href="/dashboard/characters"
          className="dash-btn dash-btn--ghost dash-btn--sm -ml-2"
        >
          <DashIcon name="arrow-left" size={15} />
          Back to characters
        </Link>
      </div>
      <PageHeader
        eyebrow="Character"
        title={character.name}
        description={
          character.description ||
          'Edit the profile, generate animations and organize this character into collections.'
        }
        actions={
          <InlineConfirm
            label="Delete character"
            confirmLabel="Delete forever"
            disabled={deleteCharacter.isPending}
            onConfirm={handleDelete}
          />
        }
      />
      {error ? (
        <p
          role="alert"
          className="mb-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}
      <div className="grid gap-6 lg:grid-cols-[minmax(0,0.92fr)_minmax(0,1.08fr)]">
        <div className="flex flex-col gap-6">
          <CharacterMediaCard character={character} />
          <CharacterProfileForm character={character} />
        </div>
        <div className="flex flex-col gap-6">
          <CharacterAnimationsCard character={character} />
          <CharacterCollectionsCard character={character} />
          <p className="text-[11px] font-medium text-ink/65">
            Generation started {character.created_at} · Model:{' '}
            {character.model_url}
          </p>
        </div>
      </div>
    </div>
  );
}
