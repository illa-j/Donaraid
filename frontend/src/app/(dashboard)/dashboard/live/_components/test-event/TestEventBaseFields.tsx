'use client';

import type { ChangeEvent } from 'react';
import type {
  FieldErrors,
  UseFormRegister,
  UseFormRegisterReturn,
} from 'react-hook-form';
import {
  EVENT_TYPES,
  EVENT_TYPE_LABELS,
  type EventPreset,
} from '../../../../_lib/live';
import type { TestEventFormValues } from '../../../../_lib/schemas';

export function TestEventBaseFields({
  idPrefix,
  register,
  errors,
  eventTypeField,
  eventKeyField,
  presetsForType,
  onTypeChange,
  onKeyChange,
}: {
  readonly idPrefix: string;
  readonly register: UseFormRegister<TestEventFormValues>;
  readonly errors: FieldErrors<TestEventFormValues>;
  readonly eventTypeField: UseFormRegisterReturn<'event_type'>;
  readonly eventKeyField: UseFormRegisterReturn<'event_key'>;
  readonly presetsForType: readonly EventPreset[];
  readonly onTypeChange: (event: ChangeEvent<HTMLSelectElement>) => void;
  readonly onKeyChange: (event: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <>
      <div>
        <label htmlFor={`${idPrefix}-type`} className="dash-label">
          Event type
        </label>
        <select
          id={`${idPrefix}-type`}
          className="dash-select"
          {...eventTypeField}
          onChange={onTypeChange}
        >
          {EVENT_TYPES.map((item) => (
            <option key={item} value={item}>
              {EVENT_TYPE_LABELS[item]}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor={`${idPrefix}-key`} className="dash-label">
          Event key
        </label>
        <input
          id={`${idPrefix}-key`}
          className="dash-input"
          list={`${idPrefix}-keys`}
          maxLength={100}
          aria-invalid={Boolean(errors.event_key)}
          {...eventKeyField}
          onChange={onKeyChange}
        />
        <datalist id={`${idPrefix}-keys`}>
          {presetsForType.map((preset) => (
            <option key={preset.key} value={preset.key}>
              {preset.name}
            </option>
          ))}
        </datalist>
      </div>
      <div>
        <label htmlFor={`${idPrefix}-name`} className="dash-label">
          Event name (optional)
        </label>
        <input
          id={`${idPrefix}-name`}
          className="dash-input"
          maxLength={100}
          placeholder="Uses trigger or preset name"
          aria-invalid={Boolean(errors.event_name)}
          {...register('event_name')}
        />
      </div>
      <div>
        <label htmlFor={`${idPrefix}-actor`} className="dash-label">
          Viewer username
        </label>
        <input
          id={`${idPrefix}-actor`}
          className="dash-input"
          maxLength={255}
          placeholder="demo_viewer"
          autoComplete="off"
          aria-invalid={Boolean(errors.actor_username)}
          {...register('actor_username')}
        />
      </div>
      <div className="sm:col-span-2">
        <label htmlFor={`${idPrefix}-event-id`} className="dash-label">
          Event ID (optional)
        </label>
        <input
          id={`${idPrefix}-event-id`}
          className="dash-input"
          maxLength={255}
          placeholder="Auto-generated — reuse the same ID to test idempotency"
          autoComplete="off"
          aria-invalid={Boolean(errors.external_event_id)}
          {...register('external_event_id')}
        />
        <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
          Idempotency key per overlay: sending the same event ID again returns
          the existing event as a duplicate instead of creating new actions.
        </p>
      </div>
    </>
  );
}
