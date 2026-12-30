'use client';

import type { ChangeEvent } from 'react';
import type {
  FieldErrors,
  UseFormRegister,
  UseFormRegisterReturn,
} from 'react-hook-form';
import type { EventPreset } from '../../../_lib/live';
import type { TestEventFormValues } from '../../../_lib/schemas';
import { TestEventBaseFields } from './test-event/TestEventBaseFields';
import { TestEventMoneyFields } from './test-event/TestEventMoneyFields';

export function TestEventFields({
  idPrefix,
  register,
  errors,
  eventTypeField,
  eventKeyField,
  presetsForType,
  isGift,
  usesCoins,
  usesAmount,
  onTypeChange,
  onKeyChange,
}: {
  readonly idPrefix: string;
  readonly register: UseFormRegister<TestEventFormValues>;
  readonly errors: FieldErrors<TestEventFormValues>;
  readonly eventTypeField: UseFormRegisterReturn<'event_type'>;
  readonly eventKeyField: UseFormRegisterReturn<'event_key'>;
  readonly presetsForType: readonly EventPreset[];
  readonly isGift: boolean;
  readonly usesCoins: boolean;
  readonly usesAmount: boolean;
  readonly onTypeChange: (event: ChangeEvent<HTMLSelectElement>) => void;
  readonly onKeyChange: (event: ChangeEvent<HTMLInputElement>) => void;
}) {
  return (
    <div className="mt-5 grid gap-4 sm:grid-cols-2">
      <TestEventBaseFields
        idPrefix={idPrefix}
        register={register}
        errors={errors}
        eventTypeField={eventTypeField}
        eventKeyField={eventKeyField}
        presetsForType={presetsForType}
        onTypeChange={onTypeChange}
        onKeyChange={onKeyChange}
      />
      <TestEventMoneyFields
        idPrefix={idPrefix}
        register={register}
        errors={errors}
        isGift={isGift}
        usesCoins={usesCoins}
        usesAmount={usesAmount}
      />
    </div>
  );
}
