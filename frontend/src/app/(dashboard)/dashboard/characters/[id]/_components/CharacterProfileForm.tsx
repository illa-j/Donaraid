'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useUpdateCharacterMutation } from '../../../../_lib/api/mutations';
import { firstFormError } from '../../../../_lib/forms';
import {
  characterProfileFormSchema,
  type CharacterProfileFormValues,
} from '../../../../_lib/schemas';
import type { Character } from '../../../../_lib/types';
import { DashIcon } from '../../../../_components/DashIcon';

export function CharacterProfileForm({
  character,
}: {
  readonly character: Character;
}) {
  const updateCharacter = useUpdateCharacterMutation();
  const [notice, setNotice] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CharacterProfileFormValues>({
    resolver: zodResolver(characterProfileFormSchema),
    defaultValues: {
      name: character.name,
      description: character.description ?? '',
      is_public: character.is_public,
    },
  });
  const error = firstFormError(errors, serverError);

  const onSubmit = async (values: CharacterProfileFormValues) => {
    setNotice(null);
    setServerError(null);
    try {
      await updateCharacter.mutateAsync({
        id: character.id,
        patch: {
          name: values.name,
          description: values.description,
          is_public: values.is_public,
        },
      });
      setNotice('Character details saved.');
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="dash-card p-5"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Character profile</h2>
      <div className="mt-4 flex flex-col gap-4">
        <div>
          <label htmlFor="character-name" className="dash-label">
            Name <span aria-hidden="true">*</span>
          </label>
          <input
            id="character-name"
            className="dash-input"
            maxLength={100}
            aria-invalid={Boolean(errors.name)}
            {...register('name')}
          />
        </div>
        <div>
          <label htmlFor="character-description" className="dash-label">
            Description
          </label>
          <textarea
            id="character-description"
            className="dash-textarea"
            maxLength={500}
            placeholder="What makes this character fun on stream?"
            aria-invalid={Boolean(errors.description)}
            {...register('description')}
          />
        </div>
        <label className="flex cursor-pointer items-start gap-3 border-2 border-ink/15 bg-mist p-3">
          <input
            type="checkbox"
            className="mt-0.5 h-4 w-4 accent-[#0b1324]"
            {...register('is_public')}
          />
          <span>
            <span className="block text-[13px] font-extrabold text-ink">
              Public character
            </span>
            <span className="mt-0.5 block text-[12px] leading-relaxed text-ink/65">
              Public characters are shown in the public character gallery.
            </span>
          </span>
        </label>
        {error ? (
          <p
            role="alert"
            className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
          >
            {error}
          </p>
        ) : null}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-4">
          <p
            className="text-[12px] font-semibold text-[#047857]"
            role={notice ? 'status' : undefined}
          >
            {notice}
          </p>
          <button
            type="submit"
            className="dash-btn dash-btn--primary"
            disabled={updateCharacter.isPending}
          >
            <DashIcon name="edit" size={15} />
            {updateCharacter.isPending ? 'Saving…' : 'Save changes'}
          </button>
        </div>
      </div>
    </form>
  );
}
