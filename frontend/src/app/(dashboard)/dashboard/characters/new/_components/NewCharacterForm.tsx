'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { firstFormError } from '../../../../_lib/forms';
import {
  characterGenerationFormSchema,
  type CharacterGenerationFormValues,
} from '../../../../_lib/schemas';
import { formatNumber } from '../../../../_lib/format';
import { useGenerationCosts, useWallet } from '../../../../_lib/selectors';
import { useDemoGenerationActions } from '../../../../_lib/use-demo-generations';
import { DashIcon } from '../../../../_components/DashIcon';
import { ImageUpload } from '../../../../_components/ImageUpload';

const MAX_PROMPT = 1024;

export function NewCharacterForm() {
  const router = useRouter();
  const wallet = useWallet();
  const cost = useGenerationCosts().character;
  const { createGeneration } = useDemoGenerationActions();
  const [serverError, setServerError] = useState<string | null>(null);
  const canAfford = wallet.balance >= cost;
  const {
    register,
    handleSubmit,
    setValue,
    control,
    formState: { errors },
  } = useForm<CharacterGenerationFormValues>({
    resolver: zodResolver(characterGenerationFormSchema),
    defaultValues: { prompt: '', image: null },
  });
  const prompt = useWatch({ control, name: 'prompt' }) ?? '';
  const image = useWatch({ control, name: 'image' });
  const error = firstFormError(errors, serverError);

  const onSubmit = (values: CharacterGenerationFormValues) => {
    setServerError(null);
    const result = createGeneration({
      type: 'character',
      prompt: values.prompt,
      input_image_url: values.image,
    });
    if (!result.ok) {
      setServerError(result.error ?? 'Could not start generation.');
      return;
    }
    router.push('/dashboard/generations');
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      noValidate
      className="dash-card flex flex-col gap-5 p-5 sm:p-6"
    >
      <ImageUpload
        value={image ?? null}
        onChange={(value) => setValue('image', value, { shouldValidate: true })}
        label="Reference photo"
        hint="Required. PNG, JPG or WebP up to 10 MB — resized in your browser."
        required
      />
      <div>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor="character-prompt" className="dash-label">
            Character prompt <span aria-hidden="true">*</span>
          </label>
          <span className="text-[11px] font-semibold text-ink/65">
            {prompt.length}/{MAX_PROMPT}
          </span>
        </div>
        <textarea
          id="character-prompt"
          className="dash-textarea"
          rows={5}
          maxLength={MAX_PROMPT}
          placeholder="A friendly moon robot with a rounded white shell, mint glowing eyes and a tiny antenna…"
          aria-describedby="character-prompt-hint"
          aria-invalid={Boolean(errors.prompt)}
          {...register('prompt')}
        />
        <p
          id="character-prompt-hint"
          className="mt-2 text-[12px] leading-relaxed text-ink/65"
        >
          Mention the silhouette, colours and mood. You can rename the character
          and edit its description after generation.
        </p>
      </div>

      {error ? (
        <p
          role="alert"
          className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2.5 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}{' '}
          {error.includes('Not enough credits') ? (
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          ) : null}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-5">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Generation cost
          </p>
          <p className="mt-1 text-[15px] font-extrabold text-ink">
            {formatNumber(cost)} credits{' '}
            <span className="text-[12px] font-semibold text-ink/65">
              (placeholder price)
            </span>
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            Demo pipeline: credits are not deducted until RunPod billing is
            connected.
          </p>
        </div>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={!canAfford}
        >
          <DashIcon name="spark" size={16} />
          Generate character
        </button>
      </div>
    </form>
  );
}
