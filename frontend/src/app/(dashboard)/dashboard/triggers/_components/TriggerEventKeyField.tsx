'use client';

import type { ChangeEvent } from 'react';
import type {
  FieldErrors,
  UseFormGetValues,
  UseFormRegisterReturn,
} from 'react-hook-form';
import { eventKeyPlaceholder, type EventPreset } from '../../../_lib/live';
import type { TriggerFormValues } from '../../../_lib/schemas';
import type { LiveEventType, LivePlatform } from '../../../_lib/types';

export function TriggerEventKeyField({
  errors,
  eventKeyField,
  eventType,
  platform,
  presets,
  keyHint,
  getValues,
  onPresetName,
  onClearError,
}: {
  readonly errors: FieldErrors<TriggerFormValues>;
  readonly eventKeyField: UseFormRegisterReturn<'event_key'>;
  readonly eventType: LiveEventType;
  readonly platform: LivePlatform;
  readonly presets: readonly EventPreset[];
  readonly keyHint: string;
  readonly getValues: UseFormGetValues<TriggerFormValues>;
  readonly onPresetName: (
    key: string,
    nextPlatform: LivePlatform,
    nextType: LiveEventType,
  ) => void;
  readonly onClearError: () => void;
}) {
  return (
    <div>
      <label htmlFor="trigger-event-key" className="dash-label">
        Event key <span aria-hidden="true">*</span>
      </label>
      <input
        id="trigger-event-key"
        className="dash-input"
        list={
          eventType === 'subscription'
            ? undefined
            : `trigger-key-presets-${platform}-${eventType}`
        }
        maxLength={100}
        readOnly={eventType === 'subscription'}
        placeholder={eventKeyPlaceholder(platform, eventType)}
        aria-invalid={Boolean(errors.event_key)}
        {...eventKeyField}
        onChange={(event: ChangeEvent<HTMLInputElement>) => {
          eventKeyField.onChange(event);
          onPresetName(
            event.target.value,
            getValues('platform'),
            getValues('event_type'),
          );
          onClearError();
        }}
      />
      {eventType !== 'subscription' ? (
        <datalist id={`trigger-key-presets-${platform}-${eventType}`}>
          {presets.map((preset) => (
            <option key={preset.key} value={preset.key}>
              {preset.name}
            </option>
          ))}
        </datalist>
      ) : null}
      <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
        {keyHint}
      </p>
    </div>
  );
}
