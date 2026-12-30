'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useCreateOverlayMutation } from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import { PLATFORM_LABELS, channelLabel } from '../../../_lib/live';
import {
  overlayFormSchema,
  type OverlayFormValues,
} from '../../../_lib/schemas';
import { useCharacters, useLiveChannels } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function CreateOverlayForm({
  onCreated,
  onIngestToken,
}: {
  readonly onCreated: (message: string) => void;
  readonly onIngestToken?: (overlayId: string, token: string) => void;
}) {
  const characters = useCharacters();
  const channels = useLiveChannels();
  const activeChannels = channels.filter((channel) => channel.is_active);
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
    defaultValues: { character_id: '', channel_id: '' },
  });
  const error =
    errors.character_id?.message ??
    errors.channel_id?.message ??
    firstFormError(errors, serverError);

  const handleCreate = async (values: OverlayFormValues) => {
    setServerError(null);
    try {
      const created = await createOverlay.mutateAsync({
        character_id: values.character_id,
        channel_id: values.channel_id,
      });
      setValue('character_id', '');
      setValue('channel_id', '');
      clearErrors();
      if (created.ingest_token) {
        onIngestToken?.(created.id, created.ingest_token);
      }
      onCreated(
        'Overlay created. Copy its ingest token now — it will not be shown again.',
      );
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  const missingCharacter = characters.length === 0;
  const missingChannel = activeChannels.length === 0;

  return (
    <form
      onSubmit={handleSubmit(handleCreate, () => setServerError(null))}
      className="dash-card h-fit p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Create an overlay</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Choose the character that performs and the active live channel the
        overlay listens to. The channel can be changed later on the overlay
        card; the character cannot.
      </p>
      {missingCharacter ? (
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
      ) : missingChannel ? (
        <div className="mt-4">
          <EmptyState
            icon="channels"
            title="No active channels available"
            description="Connect and activate a TikTok Live or YouTube channel before creating an overlay."
            action={
              <Link
                href="/dashboard/channels"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="plus" size={15} />
                Connect a channel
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
          <div>
            <label htmlFor="overlay-channel" className="dash-label">
              Live channel <span aria-hidden="true">*</span>
            </label>
            <select
              id="overlay-channel"
              className="dash-select"
              aria-invalid={Boolean(errors.channel_id)}
              aria-describedby={error ? 'overlay-create-error' : undefined}
              {...register('channel_id')}
            >
              <option value="">Choose an active channel…</option>
              {activeChannels.map((channel) => (
                <option key={channel.id} value={channel.id}>
                  {PLATFORM_LABELS[channel.platform]} · {channelLabel(channel)}
                </option>
              ))}
            </select>
            <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
              Events ingested for this overlay use the selected channel&apos;s
              platform and must match triggers for that platform.
            </p>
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
