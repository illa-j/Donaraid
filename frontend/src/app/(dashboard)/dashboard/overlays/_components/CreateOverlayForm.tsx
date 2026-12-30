'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useCreateOverlayMutation } from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import {
  overlayFormSchema,
  type OverlayFormValues,
} from '../../../_lib/schemas';
import { useCharacters } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function CreateOverlayForm({
  onCreated,
}: {
  readonly onCreated: (message: string) => void;
}) {
  const characters = useCharacters();
  const createOverlay = useCreateOverlayMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setValue,
    clearErrors,
    formState: { errors },
  } = useForm<OverlayFormValues>({
    resolver: zodResolver(overlayFormSchema),
    defaultValues: { character_id: '' },
  });
  const error = firstFormError(errors, serverError);

  const handleCreate = async (values: OverlayFormValues) => {
    setServerError(null);
    try {
      await createOverlay.mutateAsync({
        character_id: values.character_id,
      });
      setValue('character_id', '');
      clearErrors('character_id');
      onCreated(
        'Overlay created. Copy its browser source URL into OBS, or customize its scene.',
      );
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <form
      onSubmit={handleSubmit(handleCreate, () => setServerError(null))}
      className="dash-card h-fit p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Create an overlay</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Pick which character the overlay should perform with. You can change it
        later when no live session is running. New overlays start transparent —
        open Customize to pick a theme or build your own look.
      </p>
      {characters.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            icon="characters"
            title="No characters available"
            description="An overlay needs a character to perform."
            action={
              <Link
                href="/dashboard/characters/new"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="plus" size={15} />
                New character
              </Link>
            }
          />
        </div>
      ) : (
        <div className="mt-4 flex flex-col gap-4">
          <div>
            <label htmlFor="overlay-character" className="dash-label">
              Character <span aria-hidden="true">*</span>
            </label>
            <select
              id="overlay-character"
              className="dash-select"
              aria-invalid={Boolean(errors.character_id)}
              aria-describedby={error ? 'overlay-create-error' : undefined}
              {...register('character_id')}
            >
              <option value="">Choose a character…</option>
              {characters.map((character) => (
                <option key={character.id} value={character.id}>
                  {character.name}
                </option>
              ))}
            </select>
          </div>
          {error ? (
            <p
              id="overlay-create-error"
              role="alert"
              className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
            >
              {error}
            </p>
          ) : null}
          <button
            type="submit"
            className="dash-btn dash-btn--primary w-full"
            disabled={createOverlay.isPending}
          >
            <DashIcon name="plus" size={15} />
            {createOverlay.isPending ? 'Creating…' : 'Generate overlay'}
          </button>
        </div>
      )}
    </form>
  );
}
