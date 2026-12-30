'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useUpdateChannelMutation } from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import { PLATFORM_LABELS, PLATFORMS } from '../../../_lib/live';
import {
  channelFormSchema,
  type ChannelFormValues,
} from '../../../_lib/schemas';
import type { LiveChannel } from '../../../_lib/types';

export function ChannelEditForm({
  channel,
  onDone,
  onCancel,
}: {
  readonly channel: LiveChannel;
  readonly onDone: (message: { tone: 'ok' | 'error'; text: string }) => void;
  readonly onCancel: () => void;
}) {
  const updateChannel = useUpdateChannelMutation();
  const channelValues: ChannelFormValues = {
    platform: channel.platform,
    external_channel_id: channel.external_channel_id,
    display_name: channel.display_name ?? '',
    handle: channel.handle ?? '',
    avatar_url: channel.avatar_url ?? '',
  };
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ChannelFormValues>({
    resolver: zodResolver(channelFormSchema),
    defaultValues: channelValues,
  });
  const validationError = firstFormError(errors);

  const handleSave = async (values: ChannelFormValues) => {
    try {
      await updateChannel.mutateAsync({
        id: channel.id,
        patch: {
          platform: values.platform,
          external_channel_id: values.external_channel_id,
          handle: values.handle,
          display_name: values.display_name,
          avatar_url: values.avatar_url || null,
        },
      });
      onDone({ tone: 'ok', text: 'Channel saved.' });
    } catch (cause) {
      onDone({
        tone: 'error',
        text: toApiErrorMessage(cause),
      });
    }
  };

  return (
    <form
      onSubmit={handleSubmit(handleSave)}
      className="mt-4 border-t-2 border-dashed border-ink/10 pt-4"
      noValidate
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label
            htmlFor={`edit-channel-platform-${channel.id}`}
            className="dash-label"
          >
            Platform
          </label>
          <select
            id={`edit-channel-platform-${channel.id}`}
            className="dash-select"
            {...register('platform')}
          >
            {PLATFORMS.map((item) => (
              <option key={item} value={item}>
                {PLATFORM_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label
            htmlFor={`edit-channel-external-${channel.id}`}
            className="dash-label"
          >
            External channel ID
          </label>
          <input
            id={`edit-channel-external-${channel.id}`}
            className="dash-input"
            maxLength={255}
            aria-invalid={Boolean(errors.external_channel_id)}
            {...register('external_channel_id')}
          />
        </div>
        <div>
          <label
            htmlFor={`edit-channel-name-${channel.id}`}
            className="dash-label"
          >
            Display name
          </label>
          <input
            id={`edit-channel-name-${channel.id}`}
            className="dash-input"
            maxLength={255}
            aria-invalid={Boolean(errors.display_name)}
            aria-describedby={
              errors.display_name
                ? `edit-channel-error-${channel.id}`
                : undefined
            }
            {...register('display_name')}
          />
        </div>
        <div>
          <label
            htmlFor={`edit-channel-handle-${channel.id}`}
            className="dash-label"
          >
            Handle
          </label>
          <input
            id={`edit-channel-handle-${channel.id}`}
            className="dash-input"
            maxLength={255}
            aria-invalid={Boolean(errors.handle)}
            aria-describedby={
              errors.handle ? `edit-channel-error-${channel.id}` : undefined
            }
            {...register('handle')}
          />
        </div>
        <div className="sm:col-span-2">
          <label
            htmlFor={`edit-channel-avatar-${channel.id}`}
            className="dash-label"
          >
            Avatar URL
          </label>
          <input
            id={`edit-channel-avatar-${channel.id}`}
            className="dash-input"
            maxLength={1024}
            inputMode="url"
            aria-invalid={Boolean(errors.avatar_url)}
            aria-describedby={
              errors.avatar_url ? `edit-channel-error-${channel.id}` : undefined
            }
            {...register('avatar_url')}
          />
        </div>
      </div>
      {validationError ? (
        <p
          id={`edit-channel-error-${channel.id}`}
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {validationError}
        </p>
      ) : null}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button
          type="submit"
          className="dash-btn dash-btn--primary dash-btn--sm"
          disabled={updateChannel.isPending}
        >
          {updateChannel.isPending ? 'Saving…' : 'Save channel'}
        </button>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          onClick={onCancel}
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
