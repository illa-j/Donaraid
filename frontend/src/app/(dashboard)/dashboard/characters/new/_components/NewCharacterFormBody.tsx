'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { firstFormError } from '../../../../_lib/forms';
import {
  createCharacterGenerationFormSchema,
  type CharacterGenerationFormValues,
} from '../../../../_lib/schemas';
import { formatNumber } from '../../../../_lib/format';
import { useCreateGenerationMutation } from '../../../../_lib/api/mutations';
import { uploadImageFile } from '../../../../_lib/api/uploads';
import { useWallet } from '../../../../_lib/selectors';
import type { GenerationOptions } from '../../../../_lib/types';
import { DashIcon } from '../../../../_components/DashIcon';
import { ImageUpload } from '../../../../_components/ImageUpload';
import { NewCharacterProviderField } from './NewCharacterProviderField';

export function NewCharacterFormBody({
  options,
}: {
  readonly options: GenerationOptions;
}) {
  const router = useRouter();
  const wallet = useWallet();
  const createGeneration = useCreateGenerationMutation();
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const schema = createCharacterGenerationFormSchema(options.max_prompt_length);
  const {
    register,
    handleSubmit,
    setValue,
    control,
    formState: { errors },
  } = useForm<CharacterGenerationFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      provider: options.character_providers[0]?.id ?? 'hunyuan',
      prompt: '',
      image: null,
    },
  });
  const prompt = useWatch({ control, name: 'prompt' }) ?? '';
  const image = useWatch({ control, name: 'image' });
  const providerId = useWatch({ control, name: 'provider' });
  const selectedProvider = options.character_providers.find(
    (provider) => provider.id === providerId,
  );
  const cost = selectedProvider?.cost_credits ?? 0;
  const canAfford = Boolean(selectedProvider) && wallet.balance >= cost;
  const error = firstFormError(errors, serverError);
  const providerField = register('provider', {
    onChange: () => setServerError(null),
  });

  const onSubmit = async (values: CharacterGenerationFormValues) => {
    if (busy) return;
    if (!imageFile) {
      setServerError('Upload a photo so the model knows what to build.');
      return;
    }
    if (!selectedProvider) {
      setServerError('Choose a character provider.');
      return;
    }
    if (!canAfford) {
      setServerError(
        `Not enough credits. ${selectedProvider.label} costs ${formatNumber(cost)} credits.`,
      );
      return;
    }
    setServerError(null);
    setBusy(true);
    try {
      const publicUrl = await uploadImageFile(imageFile);
      await createGeneration.mutateAsync({
        type: 'character',
        provider: values.provider,
        prompt: values.prompt,
        input_image_url: publicUrl,
      });
      router.push('/dashboard/generations');
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    } finally {
      setBusy(false);
    }
  };

  if (options.character_providers.length === 0) {
    return (
      <div role="alert" className="dash-card p-5 text-[13px] font-semibold">
        No character providers are configured.
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      noValidate
      className="dash-card flex flex-col gap-5 p-5 sm:p-6"
    >
      <ImageUpload
        value={image ?? null}
        onChange={(value) => setValue('image', value, { shouldValidate: true })}
        onFileChange={setImageFile}
        label="Reference photo"
        hint="Required. PNG, JPG or WebP up to 10 MB. The original validated file is uploaded; the preview is resized locally."
        required
      />
      <NewCharacterProviderField
        providerField={providerField}
        options={options}
        selectedProvider={selectedProvider}
        walletBalance={wallet.balance}
        canAfford={canAfford}
        invalid={Boolean(errors.provider)}
      />
      <div>
        <div className="flex items-center justify-between gap-2">
          <label htmlFor="character-prompt" className="dash-label">
            Character prompt <span aria-hidden="true">*</span>
          </label>
          <span className="text-[11px] font-semibold text-ink/65">
            {prompt.length}/{options.max_prompt_length}
          </span>
        </div>
        <textarea
          id="character-prompt"
          className="dash-textarea"
          rows={5}
          maxLength={options.max_prompt_length}
          placeholder="A friendly moon robot with a rounded white shell, mint glowing eyes and a tiny antenna…"
          aria-describedby="character-prompt-hint"
          aria-invalid={Boolean(errors.prompt)}
          {...register('prompt', { onChange: () => setServerError(null) })}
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
          {error.toLowerCase().includes('not enough credits') ? (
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
            {selectedProvider?.label ?? 'Provider'} · {formatNumber(cost)}{' '}
            credits
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            Credits are charged when the job starts and automatically refunded
            if it fails, times out or is cancelled.
          </p>
        </div>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={busy || createGeneration.isPending || !canAfford}
        >
          <DashIcon name="spark" size={16} />
          {busy || createGeneration.isPending
            ? 'Starting…'
            : 'Generate character'}
        </button>
      </div>
    </form>
  );
}
