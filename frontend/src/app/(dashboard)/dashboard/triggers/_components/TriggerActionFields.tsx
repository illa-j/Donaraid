'use client';

import type { Dispatch, SetStateAction } from 'react';
import type { FieldErrors, UseFormRegister } from 'react-hook-form';
import {
  animationClipLabel,
  resolveAnimationClip,
} from '@/app/overlay/_lib/animation-clips';
import type { TriggerFormValues } from '../../../_lib/schemas';
import type { Animation, LiveTrigger } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';

export function TriggerActionFields({
  register,
  errors,
  line,
  trigger,
  characterAnimations,
  selectedClip,
  formError,
  onCancel,
  setServerError,
}: {
  readonly register: UseFormRegister<TriggerFormValues>;
  readonly errors: FieldErrors<TriggerFormValues>;
  readonly line: string;
  readonly trigger: LiveTrigger | null;
  readonly characterAnimations: readonly Animation[];
  readonly selectedClip: ReturnType<typeof resolveAnimationClip>;
  readonly formError: string | null;
  readonly onCancel: () => void;
  readonly setServerError: Dispatch<SetStateAction<string | null>>;
}) {
  return (
    <>
      <div>
        <label htmlFor="trigger-animation" className="dash-label">
          Animation
        </label>
        <select
          id="trigger-animation"
          className="dash-select"
          {...register('animation_id', {
            onChange: () => setServerError(null),
          })}
        >
          <option value="">No animation (line only)</option>
          {characterAnimations.map((animation) => {
            const clip = resolveAnimationClip(animation);
            return (
              <option key={animation.id} value={animation.id}>
                {animation.name}
                {clip ? ` · ${animationClipLabel(clip)}` : ''}
              </option>
            );
          })}
        </select>
        <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
          {characterAnimations.length === 0
            ? 'This character has no animations yet — generate one or use a line only.'
            : selectedClip
              ? `The overlay plays the “${animationClipLabel(selectedClip)}” 3D clip when this trigger fires. Only animations of the selected character are listed.`
              : 'Choose an animation clip to play on the 3D character, or leave empty for a line-only trigger. Only animations of this character are listed.'}
        </p>
      </div>

      <div>
        <label htmlFor="trigger-line" className="dash-label">
          Line
        </label>
        <textarea
          id="trigger-line"
          className="dash-textarea"
          maxLength={500}
          rows={3}
          placeholder="e.g. Aww, a rose for me? Thank you!"
          aria-invalid={Boolean(errors.line)}
          {...register('line', { onChange: () => setServerError(null) })}
        />
        <p className="mt-1.5 text-[12px] text-ink/60">
          Spoken / shown on the overlay. {line.length}/500
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="trigger-queue-ttl" className="dash-label">
            Queue TTL (seconds)
          </label>
          <input
            id="trigger-queue-ttl"
            type="number"
            min={0}
            step={1}
            inputMode="numeric"
            className="dash-input"
            aria-invalid={Boolean(errors.queue_ttl_seconds)}
            {...register('queue_ttl_seconds', {
              valueAsNumber: true,
              onChange: () => setServerError(null),
            })}
          />
          <p className="mt-1.5 text-[11px] leading-relaxed text-ink/60">
            Default 60. 0 = no expiry while queued.
          </p>
        </div>
        <div>
          <label htmlFor="trigger-priority" className="dash-label">
            Priority
          </label>
          <input
            id="trigger-priority"
            type="number"
            min={0}
            step={1}
            inputMode="numeric"
            className="dash-input"
            aria-invalid={Boolean(errors.priority)}
            {...register('priority', {
              valueAsNumber: true,
              onChange: () => setServerError(null),
            })}
          />
        </div>
      </div>

      <label
        htmlFor="trigger-enabled"
        className="flex cursor-pointer items-center gap-2.5 text-[13px] font-bold text-ink"
      >
        <input
          id="trigger-enabled"
          type="checkbox"
          defaultChecked={trigger?.is_enabled ?? true}
          className="h-4 w-4 accent-[#0b1324]"
          {...register('is_enabled')}
        />
        Enabled — include this trigger in live event matching
      </label>

      {formError ? (
        <p
          role="alert"
          className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {formError}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className="dash-btn dash-btn--primary">
          <DashIcon name="check" size={15} />
          {trigger ? 'Save changes' : 'Create trigger'}
        </button>
        {trigger ? (
          <button
            type="button"
            className="dash-btn dash-btn--secondary"
            onClick={onCancel}
          >
            Cancel
          </button>
        ) : null}
      </div>
    </>
  );
}
