'use client';

import { cx } from '@/shared/lib/cx';
import {
  REACTION_MODE_OPTIONS,
  type EventEffectId,
  type OverlayReaction,
  type ReactionMode,
} from '@/app/overlay/_lib/scene-config';
import { DashIcon } from '../DashIcon';
import { EFFECT_LABEL, REACTION_EFFECT_CHOICES } from './editor-utils';

export function ReactionPicker({
  idPrefix,
  reaction,
  onChange,
}: {
  readonly idPrefix: string;
  readonly reaction: OverlayReaction;
  readonly onChange: (next: OverlayReaction) => void;
}) {
  const selected = reaction.effects;
  const modeSelectId = `reaction-mode-${idPrefix}`;

  const toggle = (id: EventEffectId) => {
    const next = selected.includes(id)
      ? selected.filter((effect) => effect !== id)
      : [...selected, id];
    const mode: ReactionMode =
      next.length > 1
        ? reaction.mode === 'shuffle'
          ? 'shuffle'
          : 'cycle'
        : 'single';
    onChange({ mode, effects: next });
  };

  return (
    <div data-reaction-picker={idPrefix}>
      <div
        role="group"
        aria-label="Reaction effects"
        className="flex flex-wrap gap-1.5"
      >
        {REACTION_EFFECT_CHOICES.map((option) => {
          const active = selected.includes(option.id);
          return (
            <button
              key={option.id}
              type="button"
              aria-pressed={active}
              onClick={() => toggle(option.id)}
              className={cx(
                'dash-btn dash-btn--sm',
                active ? 'dash-btn--mint' : 'dash-btn--secondary',
              )}
            >
              {active ? <DashIcon name="check" size={12} /> : null}
              {option.label}
            </button>
          );
        })}
      </div>
      {selected.length > 1 ? (
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <label
            htmlFor={modeSelectId}
            className="text-[11px] font-extrabold tracking-[0.04em] text-ink/65 uppercase"
          >
            When several are picked
          </label>
          <select
            id={modeSelectId}
            className="dash-select w-auto max-w-full py-1.5 text-[12px]"
            value={reaction.mode === 'shuffle' ? 'shuffle' : 'cycle'}
            onChange={(event) =>
              onChange({
                ...reaction,
                mode: event.target.value as ReactionMode,
              })
            }
          >
            {REACTION_MODE_OPTIONS.map((option) => (
              <option key={option.id} value={option.id}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      ) : null}
      {selected.length > 0 ? (
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <p className="text-[12px] leading-relaxed font-semibold text-ink/65">
            Order:{' '}
            {selected
              .map((effect, index) => `${index + 1}. ${EFFECT_LABEL[effect]}`)
              .join(' · ')}
          </p>
          {selected.length > 1 ? (
            <button
              type="button"
              className="text-[11px] font-extrabold text-ink underline decoration-2 underline-offset-2"
              onClick={() => onChange({ mode: 'single', effects: [] })}
            >
              Clear all
            </button>
          ) : null}
        </div>
      ) : (
        <p className="mt-2 text-[11px] font-semibold text-ink/60">
          No reaction — the event still plays its line and animation.
        </p>
      )}
    </div>
  );
}
