'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { firstFormError } from '../../../_lib/forms';
import {
  animationGenerationFormSchema,
  type AnimationGenerationFormValues,
} from '../../../_lib/schemas';
import { formatNumber } from '../../../_lib/format';
import {
  useCharacters,
  useGenerationCosts,
  useWallet,
} from '../../../_lib/selectors';
import { useDemoGenerationActions } from '../../../_lib/use-demo-generations';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function AnimationGeneratorForm() {
  const characters = useCharacters();
  const wallet = useWallet();
  const cost = useGenerationCosts().animation;
  const { createGeneration } = useDemoGenerationActions();
  const [serverError, setServerError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setValue,
    clearErrors,
    control,
    formState: { errors },
  } = useForm<AnimationGenerationFormValues>({
    resolver: zodResolver(animationGenerationFormSchema),
    defaultValues: { character_id: '', prompt: '' },
  });
  const characterId = useWatch({ control, name: 'character_id' }) ?? '';
  const selectedCharacter = characters.find(
    (character) => character.id === characterId,
  );
  const canAfford = wallet.balance >= cost;
  const error = firstFormError(errors, serverError);

  const handleGenerate = (values: AnimationGenerationFormValues) => {
    setServerError(null);
    setNotice(null);
    const result = createGeneration({
      type: 'animation',
      prompt: values.prompt,
      character_id: values.character_id || null,
    });
    if (!result.ok) {
      setServerError(result.error ?? 'Could not start generation.');
      return;
    }
    setValue('prompt', '');
    clearErrors('prompt');
    setNotice('Animation job started — follow its status in Generations.');
  };

  if (characters.length === 0) {
    return (
      <div className="mt-4">
        <EmptyState
          icon="characters"
          title="Create a character first"
          description="Animations belong to a character. Generate a character, then come back to bring it to life."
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
    );
  }

  return (
    <form onSubmit={handleSubmit(handleGenerate)} className="mt-4" noValidate>
      <div className="grid gap-4 md:grid-cols-[220px_minmax(0,1fr)]">
        <div>
          <label htmlFor="animation-character" className="dash-label">
            Character
          </label>
          <select
            id="animation-character"
            className="dash-select"
            aria-invalid={Boolean(errors.character_id)}
            {...register('character_id')}
          >
            <option value="">Choose a character…</option>
            {characters.map((character) => (
              <option key={character.id} value={character.id}>
                {character.name}
              </option>
            ))}
          </select>
          {selectedCharacter ? (
            <p className="mt-2 text-[12px] font-semibold text-ink/65">
              Target: {selectedCharacter.name}
            </p>
          ) : null}
        </div>
        <div>
          <label htmlFor="animation-library-prompt" className="dash-label">
            Prompt
          </label>
          <textarea
            id="animation-library-prompt"
            className="dash-textarea min-h-[82px]"
            maxLength={1024}
            placeholder="Rocket launch — crouch, blast off and land with a happy spin…"
            aria-invalid={Boolean(errors.prompt)}
            {...register('prompt')}
          />
          <p className="mt-1.5 text-[12px] leading-relaxed text-ink/65">
            Demo mapping: keywords in the prompt/name pick the 3D clip — wave,
            dance, spin jump, kiss, riff, rocket blast, royal, moonwalk, walk,
            talk, cheer, shrug, bow or 360 spin.
          </p>
        </div>
      </div>

      {error ? (
        <p
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}{' '}
          {error.includes('Not enough credits') ? (
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          ) : null}
        </p>
      ) : null}
      {notice ? (
        <p
          role="status"
          className="mt-3 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]"
        >
          {notice}{' '}
          <Link href="/dashboard/generations" className="underline">
            Open generations
          </Link>
        </p>
      ) : null}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-4">
        <p className="text-[12px] font-semibold text-ink/65">
          {formatNumber(cost)} credits · wallet {formatNumber(wallet.balance)}{' '}
          credits
        </p>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={!canAfford}
        >
          <DashIcon name="spark" size={15} />
          Generate animation
        </button>
      </div>
    </form>
  );
}
