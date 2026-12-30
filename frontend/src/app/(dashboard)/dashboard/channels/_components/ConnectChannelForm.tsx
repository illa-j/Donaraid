'use client';

import { useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { useCreateChannelMutation } from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import { PLATFORM_LABELS, PLATFORMS } from '../../../_lib/live';
import {
  channelFormSchema,
  type ChannelFormValues,
} from '../../../_lib/schemas';
import { DashIcon } from '../../../_components/DashIcon';

export function ConnectChannelForm({
  onNotice,
  onClearNotice,
}: {
  readonly onNotice: (message: string) => void;
  readonly onClearNotice: () => void;
}) {
  const createChannel = useCreateChannelMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setValue,
    control,
    clearErrors,
    formState: { errors },
  } = useForm<ChannelFormValues>({
    resolver: zodResolver(channelFormSchema),
    defaultValues: {
      platform: 'tiktok_live',
      external_channel_id: '',
      display_name: '',
      handle: '',
      avatar_url: '',
    },
  });
  const platform = useWatch({ control, name: 'platform' }) ?? 'tiktok_live';
  const error = firstFormError(errors, serverError);

  const onSubmit = async (values: ChannelFormValues) => {
    setServerError(null);
    try {
      await createChannel.mutateAsync({
        platform: values.platform,
        external_channel_id: values.external_channel_id,
        handle: values.handle,
        display_name: values.display_name,
        avatar_url: values.avatar_url || null,
        is_active: true,
      });
      setValue('platform', values.platform);
      setValue('external_channel_id', '');
      setValue('display_name', '');
      setValue('handle', '');
      setValue('avatar_url', '');
      clearErrors();
      onNotice(`${PLATFORM_LABELS[values.platform]} channel connected.`);
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit, () => setServerError(null))}
      className="dash-card h-fit min-w-0 p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Connect a channel</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Save the channel to your Donaraid account. Platform event ingestion is
        connected separately from TikTok Live and YouTube.
      </p>
      <div className="mt-5 flex flex-col gap-4">
        <div>
          <label htmlFor="channel-platform" className="dash-label">
            Platform <span aria-hidden="true">*</span>
          </label>
          <select
            id="channel-platform"
            className="dash-select"
            {...register('platform', {
              onChange: () => {
                setValue('external_channel_id', '');
                onClearNotice();
                setServerError(null);
              },
            })}
          >
            {PLATFORMS.map((item) => (
              <option key={item} value={item}>
                {PLATFORM_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="channel-external-id" className="dash-label">
            External channel ID <span aria-hidden="true">*</span>
          </label>
          <input
            id="channel-external-id"
            className="dash-input"
            maxLength={255}
            placeholder={
              platform === 'tiktok_live' ? 'e.g. tt_123456' : 'e.g. UCxxxxxxxx'
            }
            aria-invalid={Boolean(errors.external_channel_id)}
            aria-describedby={
              errors.external_channel_id ? 'channel-connect-error' : undefined
            }
            {...register('external_channel_id')}
          />
        </div>
        <div>
          <label htmlFor="channel-display-name" className="dash-label">
            Display name
          </label>
          <input
            id="channel-display-name"
            className="dash-input"
            maxLength={255}
            placeholder="Donaraid Live"
            aria-invalid={Boolean(errors.display_name)}
            aria-describedby={
              errors.display_name ? 'channel-connect-error' : undefined
            }
            {...register('display_name')}
          />
        </div>
        <div>
          <label htmlFor="channel-handle" className="dash-label">
            Handle
          </label>
          <input
            id="channel-handle"
            className="dash-input"
            maxLength={255}
            placeholder="@donaraid"
            aria-invalid={Boolean(errors.handle)}
            aria-describedby={
              errors.handle ? 'channel-connect-error' : undefined
            }
            {...register('handle')}
          />
        </div>
        <div>
          <label htmlFor="channel-avatar" className="dash-label">
            Avatar URL
          </label>
          <input
            id="channel-avatar"
            className="dash-input"
            maxLength={1024}
            inputMode="url"
            placeholder="https://…"
            aria-invalid={Boolean(errors.avatar_url)}
            aria-describedby={
              errors.avatar_url ? 'channel-connect-error' : undefined
            }
            {...register('avatar_url')}
          />
        </div>
        {error ? (
          <p
            id="channel-connect-error"
            role="alert"
            className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
          >
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          className="dash-btn dash-btn--primary w-full"
          disabled={createChannel.isPending}
        >
          <DashIcon name="plus" size={15} />
          {createChannel.isPending ? 'Connecting…' : 'Connect channel'}
        </button>
      </div>
    </form>
  );
}
