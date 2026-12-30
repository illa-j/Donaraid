'use client';

import type { FieldErrors, UseFormRegister } from 'react-hook-form';
import type { TestEventFormValues } from '../../../../_lib/schemas';

export function TestEventMoneyFields({
  idPrefix,
  register,
  errors,
  isGift,
  usesCoins,
  usesAmount,
}: {
  readonly idPrefix: string;
  readonly register: UseFormRegister<TestEventFormValues>;
  readonly errors: FieldErrors<TestEventFormValues>;
  readonly isGift: boolean;
  readonly usesCoins: boolean;
  readonly usesAmount: boolean;
}) {
  return (
    <>
      {isGift ? (
        <div>
          <label htmlFor={`${idPrefix}-quantity`} className="dash-label">
            Gift quantity
          </label>
          <input
            id={`${idPrefix}-quantity`}
            type="number"
            min={1}
            step={1}
            inputMode="numeric"
            className="dash-input"
            aria-invalid={Boolean(errors.quantity)}
            {...register('quantity')}
          />
        </div>
      ) : null}
      {usesCoins ? (
        <div>
          <label htmlFor={`${idPrefix}-coins`} className="dash-label">
            Coin value
          </label>
          <input
            id={`${idPrefix}-coins`}
            type="number"
            min={0}
            step={1}
            inputMode="numeric"
            className="dash-input"
            placeholder="Optional"
            aria-invalid={Boolean(errors.coin_value)}
            {...register('coin_value')}
          />
        </div>
      ) : null}
      {usesAmount ? (
        <>
          <div>
            <label htmlFor={`${idPrefix}-amount`} className="dash-label">
              Amount
            </label>
            <input
              id={`${idPrefix}-amount`}
              type="number"
              min={0}
              step="0.01"
              inputMode="decimal"
              className="dash-input"
              placeholder="Optional"
              aria-invalid={Boolean(errors.amount)}
              {...register('amount')}
            />
          </div>
          <div>
            <label htmlFor={`${idPrefix}-currency`} className="dash-label">
              Currency
            </label>
            <input
              id={`${idPrefix}-currency`}
              className="dash-input"
              maxLength={8}
              placeholder="USD"
              aria-invalid={Boolean(errors.currency)}
              {...register('currency')}
            />
            <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
              Amount and currency must be provided together.
            </p>
          </div>
        </>
      ) : null}
    </>
  );
}
