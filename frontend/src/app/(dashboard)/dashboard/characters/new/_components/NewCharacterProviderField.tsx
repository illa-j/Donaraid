'use client';

import Link from 'next/link';
import type { UseFormRegisterReturn } from 'react-hook-form';
import { formatNumber } from '../../../../_lib/format';
import type {
  GenerationOptions,
  GenerationProviderOption,
} from '../../../../_lib/types';

export function NewCharacterProviderField({
  providerField,
  options,
  selectedProvider,
  walletBalance,
  canAfford,
  invalid,
}: {
  readonly providerField: UseFormRegisterReturn<'provider'>;
  readonly options: GenerationOptions;
  readonly selectedProvider: GenerationProviderOption | undefined;
  readonly walletBalance: number;
  readonly canAfford: boolean;
  readonly invalid: boolean;
}) {
  const cost = selectedProvider?.cost_credits ?? 0;
  return (
    <div>
      <label htmlFor="character-provider" className="dash-label">
        Provider <span aria-hidden="true">*</span>
      </label>
      <select
        id="character-provider"
        className="dash-select"
        aria-describedby="character-provider-description"
        aria-invalid={invalid}
        {...providerField}
      >
        {options.character_providers.map((provider) => (
          <option key={provider.id} value={provider.id}>
            {provider.label} · {formatNumber(provider.cost_credits)} credits
          </option>
        ))}
      </select>
      <div id="character-provider-description" className="mt-2">
        <p className="text-[12px] leading-relaxed text-ink/65">
          {selectedProvider?.description ??
            'Choose the model used to build your character.'}
        </p>
        <p className="mt-1 text-[12px] font-bold text-ink/75">
          {formatNumber(cost)} credits · wallet {formatNumber(walletBalance)}{' '}
          credits
        </p>
        {!canAfford && selectedProvider ? (
          <p className="mt-1 text-[12px] font-semibold text-[#a3123d]">
            Not enough credits for {selectedProvider.label}.{' '}
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          </p>
        ) : null}
      </div>
    </div>
  );
}
