'use client';

import {
  BACKGROUND_PRESETS,
  CHECKER_STYLE,
} from '@/app/overlay/_lib/scene-config';
import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { DashIcon } from '../DashIcon';

export function BackgroundPresets({
  background,
  updateBackground,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  return (
    <div
      role="group"
      aria-label="Background presets"
      className="mt-3 grid grid-cols-3 gap-2 xl:grid-cols-4 2xl:grid-cols-5"
    >
      <button
        type="button"
        aria-pressed={background.mode === 'transparent'}
        onClick={() => updateBackground({ mode: 'transparent' })}
        className="group relative flex flex-col overflow-hidden border-2 border-ink bg-white text-left shadow-[2px_2px_0_#0b1324] transition-transform hover:-translate-y-0.5"
      >
        <span
          className="relative block aspect-[4/3] w-full border-b-2 border-ink"
          style={CHECKER_STYLE}
          aria-hidden="true"
        >
          <span className="absolute inset-0 flex items-center justify-center font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            OBS
          </span>
        </span>
        <span className="block px-2 py-1.5 text-[11px] leading-tight font-extrabold text-ink">
          Transparent
        </span>
        {background.mode === 'transparent' ? (
          <span className="absolute top-1 right-1 flex h-5 w-5 items-center justify-center border-2 border-ink bg-mint">
            <DashIcon name="check" size={12} />
          </span>
        ) : null}
      </button>
      {BACKGROUND_PRESETS.map((preset) => {
        const selected =
          background.mode === 'preset' && background.presetId === preset.id;
        return (
          <button
            key={preset.id}
            type="button"
            aria-pressed={selected}
            title={preset.description}
            onClick={() =>
              updateBackground({
                mode: 'preset',
                presetId: preset.id,
              })
            }
            className="group relative flex flex-col overflow-hidden border-2 border-ink bg-white text-left shadow-[2px_2px_0_#0b1324] transition-transform hover:-translate-y-0.5"
          >
            <span
              className="block aspect-[4/3] w-full border-b-2 border-ink"
              style={preset.style}
              aria-hidden="true"
            />
            <span className="block px-2 py-1.5 text-[11px] leading-tight font-extrabold text-ink">
              {preset.label}
            </span>
            {selected ? (
              <span className="absolute top-1 right-1 flex h-5 w-5 items-center justify-center border-2 border-ink bg-mint">
                <DashIcon name="check" size={12} />
              </span>
            ) : null}
          </button>
        );
      })}
    </div>
  );
}
