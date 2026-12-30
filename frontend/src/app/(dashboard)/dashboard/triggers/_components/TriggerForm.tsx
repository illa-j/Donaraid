'use client';

import { memo, useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { resolveAnimationClip } from '@/app/overlay/_lib/animation-clips';
import { firstFormError } from '../../../_lib/forms';
import {
  triggerFormSchema,
  type TriggerFormValues,
} from '../../../_lib/schemas';
import { EVENT_PRESETS, eventKeyHint } from '../../../_lib/live';
import { useAnimations, useCharacters } from '../../../_lib/selectors';
import type {
  LiveEventType,
  LivePlatform,
  LiveTrigger,
} from '../../../_lib/types';
import { TriggerActionFields } from './TriggerActionFields';
import { TriggerFormEmptyState } from './TriggerFormEmptyState';
import { TriggerTargetFields } from './TriggerTargetFields';
import { initialTriggerValues, presetNameUpdate } from './trigger-form-utils';
import { useTriggerFormSubmit } from './useTriggerFormSubmit';

interface TriggerFormProps {
  readonly trigger: LiveTrigger | null;
  readonly defaultCharacterId: string;
  readonly onSaved: (message: string) => void;
  readonly onCancel: () => void;
}

function TriggerFormInner({
  trigger,
  defaultCharacterId,
  onSaved,
  onCancel,
}: TriggerFormProps) {
  const characters = useCharacters();
  const animations = useAnimations();
  const [serverError, setServerError] = useState<string | null>(null);
  const initial = initialTriggerValues(trigger, defaultCharacterId);
  const {
    register,
    handleSubmit,
    control,
    setValue,
    getValues,
    formState: { errors },
  } = useForm<TriggerFormValues>({
    resolver: zodResolver(triggerFormSchema),
    defaultValues: initial,
  });
  const characterId =
    useWatch({ control, name: 'character_id' }) ?? initial.character_id;
  const platform = useWatch({ control, name: 'platform' }) ?? initial.platform;
  const eventType =
    useWatch({ control, name: 'event_type' }) ?? initial.event_type;
  const animationId =
    useWatch({ control, name: 'animation_id' }) ?? initial.animation_id;
  const line = useWatch({ control, name: 'line' }) ?? initial.line;
  const formError = firstFormError(errors, serverError);
  const characterAnimations = animations.filter(
    (animation) => animation.character_id === characterId,
  );
  const selectedClip = resolveAnimationClip(
    characterAnimations.find((animation) => animation.id === animationId),
  );
  const presets = EVENT_PRESETS[platform].filter(
    (preset) => preset.eventType === eventType,
  );
  const keyHint = eventKeyHint(platform, eventType);
  const onSubmit = useTriggerFormSubmit({
    trigger,
    onSaved,
    onError: setServerError,
    onClearError: () => setServerError(null),
  });

  const applyPresetName = (
    key: string,
    nextPlatform: LivePlatform,
    nextType: LiveEventType,
  ) => {
    const nextName = presetNameUpdate(
      getValues('event_name'),
      key,
      nextPlatform,
      nextType,
    );
    if (nextName) {
      setValue('event_name', nextName, {
        shouldDirty: true,
        shouldValidate: true,
      });
    }
  };

  if (characters.length === 0) return <TriggerFormEmptyState />;

  return (
    <form
      onSubmit={handleSubmit(onSubmit, () => setServerError(null))}
      className="dash-card h-fit scroll-mt-24 p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">
        {trigger ? 'Edit trigger' : 'New trigger'}
      </h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Choose what event to listen for and what your character should do. Add
        at least one action: an animation, a line, or both. All matching
        triggers run sequentially by priority (highest first), then FIFO.
      </p>
      <div className="mt-5 flex flex-col gap-4">
        <TriggerTargetFields
          characters={characters}
          errors={errors}
          characterField={register('character_id')}
          platformField={register('platform')}
          eventTypeField={register('event_type')}
          eventKeyField={register('event_key')}
          register={register}
          platform={platform}
          eventType={eventType}
          presets={presets}
          keyHint={keyHint}
          setValue={setValue}
          getValues={getValues}
          setServerError={setServerError}
          applyPresetName={applyPresetName}
        />
        <TriggerActionFields
          register={register}
          errors={errors}
          line={line}
          trigger={trigger}
          characterAnimations={characterAnimations}
          selectedClip={selectedClip}
          formError={formError}
          onCancel={onCancel}
          setServerError={setServerError}
        />
      </div>
    </form>
  );
}

export const TriggerForm = memo(TriggerFormInner);
