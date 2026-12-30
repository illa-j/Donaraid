'use client';

import type { UseFormRegisterReturn } from 'react-hook-form';
import type { AnimationFormLimits } from '../../../_lib/schemas';

export interface AnimationGenerationFieldsProps {
  readonly idPrefix: string;
  readonly limits: AnimationFormLimits;
  readonly promptField: UseFormRegisterReturn<'prompt'>;
  readonly durationField: UseFormRegisterReturn<'duration_seconds'>;
  readonly clipNameField: UseFormRegisterReturn<'clip_name'>;
  readonly isLoopField: UseFormRegisterReturn<'is_loop'>;
  readonly invalid: {
    readonly prompt?: boolean;
    readonly duration_seconds?: boolean;
    readonly clip_name?: boolean;
    readonly is_loop?: boolean;
  };
  readonly promptLabel?: string;
  readonly promptPlaceholder?: string;
  readonly promptHint?: string;
}

export function AnimationGenerationFields({
  idPrefix,
  limits,
  promptField,
  durationField,
  clipNameField,
  isLoopField,
  invalid,
  promptLabel = 'Prompt',
  promptPlaceholder = 'Rocket launch — crouch, blast off and land with a happy spin…',
  promptHint = 'Describe the motion, timing and mood. The clip name is filled from the prompt and can be edited before submitting.',
}: AnimationGenerationFieldsProps) {
  return (
    <>
      <div>
        <label htmlFor={`${idPrefix}-prompt`} className="dash-label">
          {promptLabel}
        </label>
        <textarea
          id={`${idPrefix}-prompt`}
          className="dash-textarea min-h-[84px]"
          maxLength={limits.maxPromptLength}
          placeholder={promptPlaceholder}
          aria-invalid={Boolean(invalid.prompt)}
          {...promptField}
        />
        <p className="mt-1.5 text-[12px] leading-relaxed text-ink/65">
          {promptHint}
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor={`${idPrefix}-duration`} className="dash-label">
            Duration (seconds) <span aria-hidden="true">*</span>
          </label>
          <input
            id={`${idPrefix}-duration`}
            type="number"
            min={limits.minDuration}
            max={limits.maxDuration}
            step={1}
            inputMode="numeric"
            className="dash-input"
            aria-invalid={Boolean(invalid.duration_seconds)}
            {...durationField}
          />
          <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
            {limits.minDuration}–{limits.maxDuration} seconds.
          </p>
        </div>
        <div>
          <label htmlFor={`${idPrefix}-clip-name`} className="dash-label">
            Clip name <span aria-hidden="true">*</span>
          </label>
          <input
            id={`${idPrefix}-clip-name`}
            type="text"
            className="dash-input font-mono"
            maxLength={limits.maxClipNameLength}
            placeholder="e.g. wave_hello"
            aria-invalid={Boolean(invalid.clip_name)}
            {...clipNameField}
          />
          <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60">
            Lowercase letters, numbers, _ or -; stored as the GLB clip name.
          </p>
        </div>
      </div>
      <label
        htmlFor={`${idPrefix}-loop`}
        className="flex cursor-pointer items-start gap-2.5 border-2 border-ink/15 bg-mist p-3 text-[13px] font-bold text-ink"
      >
        <input
          id={`${idPrefix}-loop`}
          type="checkbox"
          className="mt-0.5 h-4 w-4 accent-[#0b1324]"
          {...isLoopField}
        />
        <span>
          Loop clip
          <span className="mt-0.5 block text-[12px] font-medium text-ink/60">
            Store this animation as a looping clip. Overlay actions still play
            one-shots and settle back to idle.
          </span>
        </span>
      </label>
    </>
  );
}
