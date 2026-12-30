'use client';

import type { Dispatch, SetStateAction } from 'react';
import type {
  FieldErrors,
  UseFormGetValues,
  UseFormRegister,
  UseFormRegisterReturn,
  UseFormSetValue,
} from 'react-hook-form';
import {
  EVENT_TYPES,
  EVENT_TYPE_LABELS,
  PLATFORMS,
  PLATFORM_LABELS,
  eventKeyHint as getEventKeyHint,
  type EventPreset,
} from '../../../_lib/live';
import type { TriggerFormValues } from '../../../_lib/schemas';
import type {
  Character,
  LiveEventType,
  LivePlatform,
} from '../../../_lib/types';
import { TriggerEventKeyField } from './TriggerEventKeyField';

export function TriggerTargetFields({
  characters,
  errors,
  characterField,
  platformField,
  eventTypeField,
  eventKeyField,
  register,
  platform,
  eventType,
  presets,
  keyHint,
  setValue,
  getValues,
  setServerError,
  applyPresetName,
}: {
  readonly characters: readonly Character[];
  readonly errors: FieldErrors<TriggerFormValues>;
  readonly characterField: UseFormRegisterReturn<'character_id'>;
  readonly platformField: UseFormRegisterReturn<'platform'>;
  readonly eventTypeField: UseFormRegisterReturn<'event_type'>;
  readonly eventKeyField: UseFormRegisterReturn<'event_key'>;
  readonly register: UseFormRegister<TriggerFormValues>;
  readonly platform: LivePlatform;
  readonly eventType: LiveEventType;
  readonly presets: readonly EventPreset[];
  readonly keyHint: ReturnType<typeof getEventKeyHint>;
  readonly setValue: UseFormSetValue<TriggerFormValues>;
  readonly getValues: UseFormGetValues<TriggerFormValues>;
  readonly setServerError: Dispatch<SetStateAction<string | null>>;
  readonly applyPresetName: (
    key: string,
    nextPlatform: LivePlatform,
    nextType: LiveEventType,
  ) => void;
}) {
  return (
    <>
      <div>
        <label htmlFor="trigger-character" className="dash-label">
          Character <span aria-hidden="true">*</span>
        </label>
        <select
          id="trigger-character"
          className="dash-select"
          aria-invalid={Boolean(errors.character_id)}
          {...characterField}
          onChange={(event) => {
            characterField.onChange(event);
            setValue('animation_id', '', { shouldValidate: true });
            setServerError(null);
          }}
        >
          {characters.map((character) => (
            <option key={character.id} value={character.id}>
              {character.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="trigger-platform" className="dash-label">
            Platform <span aria-hidden="true">*</span>
          </label>
          <select
            id="trigger-platform"
            className="dash-select"
            {...platformField}
            onChange={(event) => {
              platformField.onChange(event);
              applyPresetName(
                getValues('event_key'),
                event.target.value as LivePlatform,
                getValues('event_type'),
              );
              setServerError(null);
            }}
          >
            {PLATFORMS.map((item) => (
              <option key={item} value={item}>
                {PLATFORM_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="trigger-event-type" className="dash-label">
            Event type <span aria-hidden="true">*</span>
          </label>
          <select
            id="trigger-event-type"
            className="dash-select"
            {...eventTypeField}
            onChange={(event) => {
              const next = event.target.value as LiveEventType;
              eventTypeField.onChange(event);
              if (next === 'subscription') {
                setValue('event_key', 'default', { shouldValidate: true });
                applyPresetName('default', getValues('platform'), next);
              } else if (getValues('event_key') === 'default') {
                setValue('event_key', '', { shouldValidate: true });
              }
              setServerError(null);
            }}
          >
            {EVENT_TYPES.map((item) => (
              <option key={item} value={item}>
                {EVENT_TYPE_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
      </div>

      <TriggerEventKeyField
        errors={errors}
        eventKeyField={eventKeyField}
        eventType={eventType}
        platform={platform}
        presets={presets}
        keyHint={keyHint}
        getValues={getValues}
        onPresetName={applyPresetName}
        onClearError={() => setServerError(null)}
      />

      <div>
        <label htmlFor="trigger-event-name" className="dash-label">
          Event name <span aria-hidden="true">*</span>
        </label>
        <input
          id="trigger-event-name"
          className="dash-input"
          maxLength={100}
          placeholder="e.g. Rose"
          aria-invalid={Boolean(errors.event_name)}
          {...register('event_name', {
            onChange: () => setServerError(null),
          })}
        />
        <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
          Human-friendly name shown in the trigger list and event journal.
        </p>
      </div>
    </>
  );
}
