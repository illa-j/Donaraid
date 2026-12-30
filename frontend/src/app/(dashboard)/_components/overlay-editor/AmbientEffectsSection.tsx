'use client';

import { memo } from 'react';

import { cx } from '@/shared/lib/cx';
import {
  ACCENT_SWATCHES,
  AMBIENT_EFFECTS,
  type AmbientEffectId,
  type EffectIntensity,
  type OverlayEffectsSettings,
} from '@/app/overlay/_lib/scene-config';
import { DashIcon } from '../DashIcon';

function AmbientEffectsSectionInner({
  ambient,
  intensity,
  accent,
  updateEffects,
  toggleAmbient,
}: {
  readonly ambient: readonly AmbientEffectId[];
  readonly intensity: EffectIntensity;
  readonly accent: string;
  readonly updateEffects: (patch: Partial<OverlayEffectsSettings>) => void;
  readonly toggleAmbient: (id: AmbientEffectId) => void;
}) {
  const effects = { ambient, intensity, accent };
  return (
    <section
      aria-labelledby="overlay-ambient-heading"
      className="border-t-2 border-dashed border-ink/10 pt-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-ambient-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Ambient effects
        </h3>
        <div className="flex items-center gap-2">
          <span className="dash-badge dash-badge--neutral">
            {effects.ambient.length} active
          </span>
          {effects.ambient.length > 0 ? (
            <button
              type="button"
              className="dash-btn dash-btn--ghost dash-btn--sm"
              onClick={() => updateEffects({ ambient: [] })}
            >
              Clear all
            </button>
          ) : null}
        </div>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong>{' '}
        continuous atmosphere that runs the whole stream, even between events.
        Stack any combination — particles share one lightweight canvas, while
        scanlines, rays and glow are pure CSS. Keep 2–4 effects for the busiest
        scenes.
      </p>

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor="overlay-fx-intensity" className="dash-label">
            Effect intensity
          </label>
          <select
            id="overlay-fx-intensity"
            className="dash-select"
            value={effects.intensity}
            onChange={(event) =>
              updateEffects({
                intensity: event.target.value as 'low' | 'medium' | 'high',
              })
            }
          >
            <option value="low">Low — subtle</option>
            <option value="medium">Medium — balanced</option>
            <option value="high">High — party mode</option>
          </select>
        </div>
        <div>
          <p className="dash-label">Accent color</p>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="color"
              aria-label="Custom accent color"
              value={effects.accent}
              onChange={(event) =>
                updateEffects({ accent: event.target.value })
              }
              className="h-10 w-12 cursor-pointer border-2 border-ink bg-white p-1"
            />
            {ACCENT_SWATCHES.map((color) => {
              const active =
                effects.accent.toLowerCase() === color.toLowerCase();
              return (
                <button
                  key={color}
                  type="button"
                  aria-label={`Accent color ${color}`}
                  aria-pressed={active}
                  title={color}
                  onClick={() => updateEffects({ accent: color })}
                  className={cx(
                    'relative h-8 w-8 border-2 border-ink shadow-[2px_2px_0_#0b1324]',
                    active &&
                      'outline outline-[3px] outline-offset-2 outline-[#1d4ed8]',
                  )}
                  style={{ backgroundColor: color }}
                >
                  {active ? (
                    <span className="absolute inset-0 flex items-center justify-center">
                      <span className="flex h-5 w-5 items-center justify-center border-2 border-ink bg-white">
                        <DashIcon name="check" size={11} />
                      </span>
                    </span>
                  ) : null}
                </button>
              );
            })}
            <span className="font-mono text-[11px] font-semibold text-ink/65">
              {effects.accent}
            </span>
          </div>
        </div>
      </div>

      <div
        role="group"
        aria-label="Ambient effects"
        className="mt-3 flex flex-wrap gap-2"
      >
        {AMBIENT_EFFECTS.map((effect) => {
          const active = effects.ambient.includes(effect.id);
          return (
            <button
              key={effect.id}
              type="button"
              aria-pressed={active}
              title={effect.description}
              onClick={() => toggleAmbient(effect.id)}
              className={cx(
                'dash-btn dash-btn--sm',
                active ? 'dash-btn--mint' : 'dash-btn--secondary',
              )}
            >
              {active ? <DashIcon name="check" size={13} /> : null}
              {effect.label}
              <span className="font-mono text-[9px] font-bold text-ink/65">
                {effect.kind === 'canvas' ? 'FX' : 'CSS'}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export const AmbientEffectsSection = memo(AmbientEffectsSectionInner);
