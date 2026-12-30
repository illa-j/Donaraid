'use client';

import { memo, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { firstFormError } from '../../../_lib/forms';
import { findMatchingTriggers } from '../../../_lib/trigger-matching';
import { PLATFORM_LABELS } from '../../../_lib/live';
import { useSendTestEventMutation } from '../../../_lib/api/mutations';
import {
  useChannelById,
  useCharacterById,
  useLiveTriggers,
} from '../../../_lib/selectors';
import type { LiveEventType, Overlay } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { TestEventFields } from './TestEventFields';
import { TestEventMatchPreview } from './TestEventMatchPreview';
import { TestEventPresets } from './TestEventPresets';
import { TestEventResultMessage } from './TestEventResultMessage';
import { firstPreset, type StatusTone } from './helpers';
import {
  buildTestEventInput,
  resolveTestEventMessage,
} from './test-event-utils';
import { useTestEventForm } from './useTestEventForm';

function TestEventPanelInner({
  overlay,
  idPrefix,
  embedded = false,
}: {
  readonly overlay: Overlay;
  readonly idPrefix?: string;
  readonly embedded?: boolean;
}) {
  const channel = useChannelById(overlay.channel_id);
  const platform = channel?.platform ?? 'tiktok_live';
  const character = useCharacterById(overlay.character_id);
  const liveTriggers = useLiveTriggers();
  const sendTestEvent = useSendTestEventMutation(overlay.id);
  const [message, setMessage] = useState<{
    tone: StatusTone;
    text: string;
  } | null>(null);
  const {
    form,
    eventType,
    eventKey,
    presetsForType,
    applyPreset,
    applyKeyChange,
  } = useTestEventForm(platform);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = form;
  const matchedTriggers = findMatchingTriggers(
    { live_triggers: liveTriggers },
    overlay.character_id,
    platform,
    eventType,
    eventKey,
  );
  const isGift = eventType === 'gift';
  const usesCoins = platform === 'tiktok_live' && isGift;
  const usesAmount =
    platform === 'youtube' &&
    (eventType === 'gift' || eventType === 'paid_follow');
  const validationError = firstFormError(errors);
  const displayedMessage = validationError
    ? { tone: 'error' as StatusTone, text: validationError }
    : message;
  const prefix = idPrefix ?? `test-event-${overlay.id}`;

  const onSubmit = async (
    values: Parameters<typeof buildTestEventInput>[0],
  ) => {
    setMessage(null);
    try {
      const result = await sendTestEvent.mutateAsync(
        buildTestEventInput(values, platform),
      );
      setMessage(resolveTestEventMessage(result, matchedTriggers));
    } catch (cause) {
      setMessage({ tone: 'error', text: toApiErrorMessage(cause) });
    }
  };

  const eventTypeField = register('event_type');
  const eventKeyField = register('event_key');

  if (!channel) {
    return (
      <div
        role="alert"
        className={
          embedded
            ? 'border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]'
            : 'dash-card border-[#c9184a] p-5 text-[13px] font-semibold text-[#a3123d]'
        }
      >
        This overlay is not bound to an available channel. Choose a channel on
        the overlay card first.
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit(onSubmit, () => setMessage(null))}
      className={embedded ? '' : 'dash-card p-5 sm:p-6'}
      noValidate
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Send a test event
          </h2>
          <p className="mt-1 max-w-[560px] text-[13px] leading-relaxed text-ink/60">
            Sends a real event for this overlay on {PLATFORM_LABELS[platform]}{' '}
            for {character?.name ?? 'this character'}. It is logged in Live
            events and matching triggers queue actions for the connected
            overlay.
          </p>
        </div>
        <span className="dash-badge dash-badge--neutral">
          Overlay test event
        </span>
      </div>
      <TestEventPresets
        platform={platform}
        onApply={(preset) => applyPreset(preset, () => setMessage(null))}
      />
      <TestEventFields
        idPrefix={prefix}
        register={register}
        errors={errors}
        eventTypeField={eventTypeField}
        eventKeyField={eventKeyField}
        presetsForType={presetsForType}
        isGift={isGift}
        usesCoins={usesCoins}
        usesAmount={usesAmount}
        onTypeChange={(event) => {
          eventTypeField.onChange(event);
          applyPreset(
            firstPreset(platform, event.target.value as LiveEventType),
            () => setMessage(null),
          );
        }}
        onKeyChange={(event) => {
          eventKeyField.onChange(event);
          applyKeyChange(event.target.value);
        }}
      />
      <TestEventMatchPreview
        matchedTriggers={matchedTriggers}
        eventType={eventType}
        lookupKey={eventKey}
      />
      <TestEventResultMessage message={displayedMessage} />
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={sendTestEvent.isPending}
        >
          <DashIcon name="events" size={15} />
          {sendTestEvent.isPending ? 'Sending…' : 'Send test event'}
        </button>
        <p className="text-[12px] font-medium text-ink/60">
          Matching actions are queued by priority; the overlay acknowledges each
          one after playback. Actions past their queue TTL are skipped.
        </p>
      </div>
    </form>
  );
}

export const TestEventPanel = memo(TestEventPanelInner);
