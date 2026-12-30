'use client';

import { useEffect, useMemo, useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { firstFormError } from '../../../../../_lib/forms';
import {
  animationFormLimits,
  createAnimationPromptFormSchema,
  type AnimationPromptFormValues,
} from '../../../../../_lib/schemas';
import { formatNumber } from '../../../../../_lib/format';
import { useCreateGenerationMutation } from '../../../../../_lib/api/mutations';
import { slugifyClipName } from '../../../../../_lib/generations';
import { useCharacterRigError, useWallet } from '../../../../../_lib/selectors';
import type { Character, GenerationOptions } from '../../../../../_lib/types';
import { DashIcon } from '../../../../../_components/DashIcon';
import { AnimationFormFeedback } from '../../../../animations/_components/AnimationFormFeedback';
import { AnimationGenerationFields } from '../../../../animations/_components/AnimationGenerationFields';
import { AnimationRigWarning } from '../../../../animations/_components/AnimationRigWarning';

export function AnimationGeneratorInlineFormBody({
  character,
  options,
}: {
  readonly character: Character;
  readonly options: GenerationOptions;
}) {
  const wallet = useWallet();
  const createGeneration = useCreateGenerationMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [clipEdited, setClipEdited] = useState(false);
  const limits = useMemo(() => animationFormLimits(options), [options]);
  const schema = useMemo(
    () => createAnimationPromptFormSchema(limits),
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
  } = useForm<AnimationPromptFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      prompt: '',
      duration_seconds: defaultDuration,
      clip_name: '',
      is_loop: false,
    },
  });
  const prompt = useWatch({ control, name: 'prompt' }) ?? '';
  const rigError = useCharacterRigError(character);
  const blocked = !character.is_rigged;
  const cost = options.animation_cost_credits;
  const canAfford = wallet.balance >= cost;
  const error = firstFormError(errors, serverError);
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

  const onSubmit = async (values: AnimationPromptFormValues) => {
    setServerError(null);
    setNotice(null);
    if (!character.is_rigged) {
      setServerError(rigError ?? 'This character is not rigged yet.');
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
        character_id: character.id,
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
      setNotice(
        'Animation job started. It will appear below and in Generations.',
      );
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="mt-5 border-t-2 border-dashed border-ink/10 pt-5"
      noValidate
    >
      <AnimationRigWarning rigged={character.is_rigged} rigError={rigError} />
      <div className="flex flex-col gap-4">
        <AnimationGenerationFields
          idPrefix="character-animation"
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
          promptLabel="Generate a new animation"
          promptPlaceholder="Wave hello with a big cheerful wave…"
        />
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p className="text-[12px] font-semibold text-ink/65">
          {formatNumber(cost)} credits · balance {formatNumber(wallet.balance)}
        </p>
        <button
          type="submit"
          className="dash-btn dash-btn--mint"
          disabled={blocked || !canAfford || createGeneration.isPending}
        >
          <DashIcon name="spark" size={15} />
          {createGeneration.isPending ? 'Starting…' : 'Generate animation'}
        </button>
      </div>
      <AnimationFormFeedback error={error} notice={notice} />
    </form>
  );
}
