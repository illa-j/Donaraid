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
import type { LiveEventType } from '../../../../_lib/types';

export function TestEventBaseFields({
  register,
  errors,
  eventTypeField,
  eventKeyField,
  eventType,
  sessionId,
  presetsForType,
  onTypeChange,
  onKeyChange,
}: {
  readonly register: UseFormRegister<TestEventFormValues>;
  readonly errors: FieldErrors<TestEventFormValues>;
  readonly eventTypeField: UseFormRegisterReturn<'event_type'>;
  readonly eventKeyField: UseFormRegisterReturn<'event_key'>;
  readonly eventType: LiveEventType;
  readonly sessionId: string;
  readonly presetsForType: readonly EventPreset[];
  readonly onTypeChange: (event: ChangeEvent<HTMLSelectElement>) => void;
  readonly onKeyChange: (event: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <>
      <div>
        <label htmlFor="test-event-type" className="dash-label">
          Event type
        </label>
        <select
          id="test-event-type"
          className="dash-select"
          {...eventTypeField}
          onChange={(event) => onTypeChange(event)}
        >
          {EVENT_TYPES.map((item) => (
            <option key={item} value={item}>
              {EVENT_TYPE_LABELS[item]}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor="test-event-key" className="dash-label">
          Event key
        </label>
        <input
          id="test-event-key"
          className="dash-input"
          list={
            eventType === 'subscription'
              ? undefined
              : `test-event-keys-${sessionId}`
          }
          maxLength={100}
          readOnly={eventType === 'subscription'}
          aria-invalid={Boolean(errors.event_key)}
          {...eventKeyField}
          onChange={(event) => onKeyChange(event)}
        />
        {eventType !== 'subscription' ? (
          <datalist id={`test-event-keys-${sessionId}`}>
            {presetsForType.map((preset) => (
              <option key={preset.key} value={preset.key}>
                {preset.name}
              </option>
            ))}
          </datalist>
        ) : null}
      </div>
      <div>
        <label htmlFor="test-event-name" className="dash-label">
          Event name (optional)
        </label>
        <input
          id="test-event-name"
          className="dash-input"
          maxLength={100}
          placeholder="Uses trigger or preset name"
          aria-invalid={Boolean(errors.event_name)}
          {...register('event_name')}
        />
      </div>
      <div>
        <label htmlFor="test-event-actor" className="dash-label">
          Viewer username
        </label>
        <input
          id="test-event-actor"
          className="dash-input"
          maxLength={255}
          placeholder="demo_viewer"
          autoComplete="off"
          aria-invalid={Boolean(errors.actor_username)}
          {...register('actor_username')}
        />
      </div>
      <div className="sm:col-span-2">
        <label htmlFor="test-event-external-id" className="dash-label">
          External event ID (optional)
        </label>
        <input
          id="test-event-external-id"
          className="dash-input"
          maxLength={255}
          placeholder="Auto-generated — reuse the same ID to test idempotency"
          autoComplete="off"
          aria-invalid={Boolean(errors.external_event_id)}
          {...register('external_event_id')}
        />
        <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
          Per-session dedupe key: a second event with the same ID in this
          session is ignored as a duplicate.
        </p>
      </div>
    </>
  );
}
