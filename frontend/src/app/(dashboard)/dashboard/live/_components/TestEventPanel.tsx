'use client';

import { memo, useState } from 'react';
import { firstFormError } from '../../../_lib/forms';
import { findMatchingTrigger } from '../../../_lib/trigger-matching';
import { PLATFORM_LABELS } from '../../../_lib/live';
import { processDemoLiveEvent } from '../../../_lib/demo-live-store';
import {
  useAnimations,
  useCharacters,
  useLiveEvents,
  useLiveTriggers,
} from '../../../_lib/selectors';
import type { LiveEventType, StreamSession } from '../../../_lib/types';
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

function TestEventPanelInner({ session }: { readonly session: StreamSession }) {
  const liveTriggers = useLiveTriggers();
  const characters = useCharacters();
  const animations = useAnimations();
  const liveEvents = useLiveEvents();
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
  } = useTestEventForm(session);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = form;
  const character = characters.find((item) => item.id === session.character_id);
  const lookupKey = eventType === 'subscription' ? 'default' : eventKey;
  const matchedTrigger = findMatchingTrigger(
    { live_triggers: liveTriggers },
    session.character_id,
    session.platform,
    eventType,
    lookupKey,
  );
  const isGift = eventType === 'gift';
  const usesCoins = session.platform === 'tiktok_live' && isGift;
  const usesAmount =
    session.platform === 'youtube' &&
    (eventType === 'gift' || eventType === 'paid_subscription');
  const validationError = firstFormError(errors);
  const displayedMessage = validationError
    ? { tone: 'error' as StatusTone, text: validationError }
    : message;

  const onSubmit = (values: Parameters<typeof buildTestEventInput>[0]) => {
    setMessage(null);
    const result = processDemoLiveEvent(
      buildTestEventInput(values, session.platform),
      {
        session,
        triggers: liveTriggers,
        animations,
        existingEvents: liveEvents,
      },
    );
    setMessage(resolveTestEventMessage(result, liveTriggers));
  };

  const eventTypeField = register('event_type');
  const eventKeyField = register('event_key');

  return (
    <form
      onSubmit={handleSubmit(onSubmit, () => setMessage(null))}
      className="dash-card p-5 sm:p-6"
      noValidate
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Send a test event
          </h2>
          <p className="mt-1 max-w-[560px] text-[13px] leading-relaxed text-ink/60">
            Simulates a {PLATFORM_LABELS[session.platform]} webhook for{' '}
            {character?.name ?? 'this character'}. Events are normalised to type
            + key and matched against enabled triggers.
          </p>
        </div>
        <span className="dash-badge dash-badge--neutral">Demo webhook</span>
      </div>
      <TestEventPresets
        platform={session.platform}
        onApply={(preset) => applyPreset(preset, () => setMessage(null))}
      />
      <TestEventFields
        register={register}
        errors={errors}
        eventTypeField={eventTypeField}
        eventKeyField={eventKeyField}
        eventType={eventType}
        sessionId={session.id}
        presetsForType={presetsForType}
        isGift={isGift}
        usesCoins={usesCoins}
        usesAmount={usesAmount}
        onTypeChange={(event) => {
          eventTypeField.onChange(event);
          applyPreset(
            firstPreset(session.platform, event.target.value as LiveEventType),
            () => setMessage(null),
          );
        }}
        onKeyChange={(event) => {
          eventKeyField.onChange(event);
          applyKeyChange(event.target.value);
        }}
      />
      <TestEventMatchPreview
        matchedTrigger={matchedTrigger}
        eventType={eventType}
        lookupKey={lookupKey}
      />
      <TestEventResultMessage message={displayedMessage} />
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button type="submit" className="dash-btn dash-btn--primary">
          <DashIcon name="events" size={15} />
          Send test event
        </button>
        <p className="text-[12px] font-medium text-ink/60">
          Playback: received → queued → played (about 2.3s in the demo).
        </p>
      </div>
    </form>
  );
}

export const TestEventPanel = memo(TestEventPanelInner);
