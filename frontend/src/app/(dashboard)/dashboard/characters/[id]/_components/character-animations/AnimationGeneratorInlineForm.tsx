'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { firstFormError } from '../../../../../_lib/forms';
import { formatNumber } from '../../../../../_lib/format';
import {
  animationPromptFormSchema,
  type AnimationPromptFormValues,
} from '../../../../../_lib/schemas';
import { useGenerationCosts, useWallet } from '../../../../../_lib/selectors';
import { useDemoGenerationActions } from '../../../../../_lib/use-demo-generations';
import { DashIcon } from '../../../../../_components/DashIcon';

export function AnimationGeneratorInlineForm({
  characterId,
}: {
  readonly characterId: string;
}) {
  const wallet = useWallet();
  const cost = useGenerationCosts().animation;
  const { createGeneration } = useDemoGenerationActions();
  const [serverError, setServerError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setValue,
    clearErrors,
    formState: { errors },
  } = useForm<AnimationPromptFormValues>({
    resolver: zodResolver(animationPromptFormSchema),
    defaultValues: { prompt: '' },
  });
  const error = firstFormError(errors, serverError);
  const canAfford = wallet.balance >= cost;

  const onSubmit = (values: AnimationPromptFormValues) => {
    setServerError(null);
    setNotice(null);
    const result = createGeneration({
      type: 'animation',
      prompt: values.prompt,
      character_id: characterId,
    });
    if (!result.ok) {
      setServerError(result.error ?? 'Could not start generation.');
      return;
    }
    setValue('prompt', '');
    clearErrors('prompt');
    setNotice(
      'Animation job started. It will appear below and in Generations.',
    );
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="mt-5 border-t-2 border-dashed border-ink/10 pt-5"
      noValidate
    >
      <label htmlFor="animation-prompt" className="dash-label">
        Generate a new animation
      </label>
      <textarea
        id="animation-prompt"
        className="dash-textarea min-h-[84px]"
        placeholder="Wave hello with a big cheerful wave…"
        maxLength={1024}
        aria-invalid={Boolean(errors.prompt)}
        {...register('prompt')}
      />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p className="text-[12px] font-semibold text-ink/65">
          {formatNumber(cost)} credits · balance {formatNumber(wallet.balance)}
        </p>
        <button
          type="submit"
          className="dash-btn dash-btn--mint"
          disabled={!canAfford}
        >
          <DashIcon name="spark" size={15} />
          Generate animation
        </button>
      </div>
      {error ? (
        <p
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}{' '}
          {error.includes('Not enough credits') ? (
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          ) : null}
        </p>
      ) : null}
      {notice ? (
        <p
          role="status"
          className="mt-3 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]"
        >
          {notice}
        </p>
      ) : null}
    </form>
  );
}
