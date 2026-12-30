'use client';

import { memo } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { firstFormError } from '../../../_lib/forms';
import { goLiveFormSchema, type GoLiveFormValues } from '../../../_lib/schemas';
import {
  useCharacters,
  useLiveChannels,
  useLiveTriggers,
  useOverlays,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { GoLiveSummaryCard } from './golive/GoLiveSummaryCard';
import { GoLiveTargetFields } from './golive/GoLiveTargetFields';
import { GoLiveWarnings } from './golive/GoLiveWarnings';
import { useGoLiveSubmit } from './golive/useGoLiveSubmit';

function GoLiveFormInner({
  onNotice,
}: {
  readonly onNotice: (message: string) => void;
}) {
  const liveChannels = useLiveChannels();
  const overlays = useOverlays();
  const characters = useCharacters();
  const liveTriggers = useLiveTriggers();
  const activeChannels = liveChannels.filter((channel) => channel.is_active);
  const activeOverlays = overlays.filter(
    (overlay) =>
      overlay.is_active &&
      characters.some((character) => character.id === overlay.character_id),
  );
  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<GoLiveFormValues>({
    resolver: zodResolver(goLiveFormSchema),
    defaultValues: {
      channel_id: activeChannels[0]?.id ?? '',
      overlay_id: activeOverlays[0]?.id ?? '',
      title: '',
    },
  });
  const channelId =
    useWatch({ control, name: 'channel_id' }) ?? activeChannels[0]?.id ?? '';
  const overlayId =
    useWatch({ control, name: 'overlay_id' }) ?? activeOverlays[0]?.id ?? '';
  const channel =
    activeChannels.find((item) => item.id === channelId) ?? activeChannels[0];
  const overlay =
    activeOverlays.find((item) => item.id === overlayId) ?? activeOverlays[0];
  const overlayCharacter = overlay
    ? characters.find((item) => item.id === overlay.character_id)
    : undefined;
  const matchingTriggers =
    channel && overlay
      ? liveTriggers.filter(
          (trigger) =>
            trigger.is_enabled &&
            trigger.character_id === overlay.character_id &&
            trigger.platform === channel.platform,
        )
      : [];
  const { serverError, setServerError, isPending, onSubmit } = useGoLiveSubmit({
    channel,
    overlay,
    overlayCharacter,
    onNotice,
  });
  const error = firstFormError(errors, serverError);

  return (
    <form
      onSubmit={handleSubmit(onSubmit, () => setServerError(null))}
      className="dash-card p-5 sm:p-6"
      noValidate
    >
      <h2 className="text-[18px] font-extrabold text-ink">Go live</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Pick an active channel and overlay. The overlay&apos;s character becomes
        the live host and only that character&apos;s triggers match events
        during the session.
      </p>
      <GoLiveWarnings
        hasChannels={activeChannels.length > 0}
        hasOverlays={activeOverlays.length > 0}
      />
      <GoLiveTargetFields
        register={register}
        errors={errors}
        activeChannels={activeChannels}
        activeOverlays={activeOverlays}
        characters={characters}
        onClearError={() => setServerError(null)}
      />
      <div className="mt-5 flex flex-col gap-4">
        <GoLiveSummaryCard
          channel={channel}
          overlay={overlay}
          character={overlayCharacter}
          triggerCount={matchingTriggers.length}
        />
        {error ? (
          <p
            id="go-live-error"
            role="alert"
            className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
          >
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          className="dash-btn dash-btn--primary w-full sm:w-auto"
          disabled={
            activeChannels.length === 0 ||
            activeOverlays.length === 0 ||
            isPending
          }
        >
          <DashIcon name="live" size={16} />
          Start live session
        </button>
      </div>
    </form>
  );
}

export const GoLiveForm = memo(GoLiveFormInner);
