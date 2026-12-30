'use client';

import { useEffect, useMemo, useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { firstFormError } from '../../../_lib/forms';
import {
  animationFormLimits,
  createAnimationGenerationFormSchema,
  type AnimationGenerationFormValues,
} from '../../../_lib/schemas';
import { formatNumber } from '../../../_lib/format';
import { useCreateGenerationMutation } from '../../../_lib/api/mutations';
import { slugifyClipName } from '../../../_lib/generations';
import {
  useCharacterRigError,
  useCharacters,
  useWallet,
} from '../../../_lib/selectors';
import type { GenerationOptions } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { AnimationCharacterSelect } from './AnimationCharacterSelect';
import { AnimationFormFeedback } from './AnimationFormFeedback';
import { AnimationGenerationFields } from './AnimationGenerationFields';
import { AnimationGeneratorEmptyState } from './AnimationGeneratorEmptyState';
import { AnimationRigWarning } from './AnimationRigWarning';

export function AnimationGeneratorFormBody({
  options,
}: {
  readonly options: GenerationOptions;
}) {
  const characters = useCharacters();
  const wallet = useWallet();
  const createGeneration = useCreateGenerationMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [clipEdited, setClipEdited] = useState(false);
  const limits = useMemo(() => animationFormLimits(options), [options]);
  const schema = useMemo(
    () => createAnimationGenerationFormSchema(limits),
    [limits],
  );
  const defaultDuration = options.animation_duration_seconds.default;
  const {
    register,
    handleSubmit,
    setValue,
    clearErrors,
    control,
    formState: { errors, isSubmitted },
  } = useForm<AnimationGenerationFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      character_id: '',
      prompt: '',
      duration_seconds: defaultDuration,
      clip_name: '',
      is_loop: false,
    },
  });
  const characterId = useWatch({ control, name: 'character_id' }) ?? '';
  const prompt = useWatch({ control, name: 'prompt' }) ?? '';
  const selectedCharacter = characters.find(
    (character) => character.id === characterId,
  );
  const rigError = useCharacterRigError(selectedCharacter);
  const blocked = Boolean(selectedCharacter && !selectedCharacter.is_rigged);
  const cost = options.animation_cost_credits;
  const canAfford = wallet.balance >= cost;
  const error = firstFormError(errors, serverError);
  const characterField = register('character_id', {
    onChange: () => setServerError(null),
  });
  const promptField = register('prompt', {
    onChange: () => setServerError(null),
  });
  const durationField = register('duration_seconds', {
    valueAsNumber: true,
    onChange: () => setServerError(null),
  });
  const clipNameField = register('clip_name', {
    onChange: () => {
      setClipEdited(true);
      setServerError(null);
    },
  });
  const isLoopField = register('is_loop', {
    onChange: () => setServerError(null),
  });

  useEffect(() => {
    if (clipEdited) return;
    setValue(
      'clip_name',
      slugifyClipName(prompt, options.max_clip_name_length),
      {
        shouldDirty: true,
        shouldValidate: isSubmitted && prompt.trim().length > 0,
      },
    );
  }, [clipEdited, isSubmitted, options.max_clip_name_length, prompt, setValue]);

  const handleGenerate = async (values: AnimationGenerationFormValues) => {
    setServerError(null);
    setNotice(null);
    const character = characters.find(
      (item) => item.id === values.character_id,
    );
    if (!character || !character.is_rigged) {
      setServerError(
        character
          ? (rigError ?? 'This character is not rigged yet.')
          : 'Choose a character for this animation.',
      );
      return;
    }
    if (!canAfford) {
      setServerError(
        `Not enough credits. Animation generation costs ${formatNumber(cost)} credits.`,
      );
      return;
    }
    try {
      await createGeneration.mutateAsync({
        type: 'animation',
        prompt: values.prompt,
        character_id: values.character_id,
        duration_seconds: values.duration_seconds,
        clip_name: values.clip_name,
        is_loop: values.is_loop,
      });
      setClipEdited(false);
      setValue('prompt', '');
      setValue('clip_name', '');
      setValue('duration_seconds', defaultDuration);
      setValue('is_loop', false);
      clearErrors();
      setNotice('Animation job started — follow its status in Generations.');
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  if (characters.length === 0) return <AnimationGeneratorEmptyState />;

  return (
    <form onSubmit={handleSubmit(handleGenerate)} className="mt-4" noValidate>
      <AnimationCharacterSelect
        characterField={characterField}
        characters={characters}
        invalid={Boolean(errors.character_id)}
      />
      {selectedCharacter && rigError ? (
        <AnimationRigWarning
          rigged={selectedCharacter.is_rigged}
          rigError={rigError}
        />
      ) : null}
      <div className="mt-4 flex flex-col gap-4">
        <AnimationGenerationFields
          idPrefix="animation-library"
          limits={limits}
          promptField={promptField}
          durationField={durationField}
          clipNameField={clipNameField}
          isLoopField={isLoopField}
          invalid={{
            prompt: Boolean(errors.prompt),
            duration_seconds: Boolean(errors.duration_seconds),
            clip_name: Boolean(errors.clip_name),
            is_loop: Boolean(errors.is_loop),
          }}
        />
      </div>

      <AnimationFormFeedback error={error} notice={notice} />

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-4">
        <p className="text-[12px] font-semibold text-ink/65">
          {formatNumber(cost)} credits · wallet {formatNumber(wallet.balance)}{' '}
          credits · charged on start and refunded on fail, timeout or cancel
        </p>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={!canAfford || blocked || createGeneration.isPending}
        >
          <DashIcon name="spark" size={15} />
          {createGeneration.isPending ? 'Starting…' : 'Generate animation'}
        </button>
      </div>
    </form>
  );
}
