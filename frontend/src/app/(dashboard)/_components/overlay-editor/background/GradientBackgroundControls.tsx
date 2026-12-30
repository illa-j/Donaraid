'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';

export function GradientBackgroundControls({
  background,
  updateBackground,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  return (
    <div className="mt-3 grid gap-3 border-2 border-ink/10 bg-mist p-3 sm:grid-cols-2">
      <label className="flex items-center gap-2 text-[12px] font-extrabold text-ink">
        <input
          type="color"
          aria-label="Gradient start color"
          value={background.gradientFrom}
          onChange={(event) =>
            updateBackground({ gradientFrom: event.target.value })
          }
          className="h-10 w-12 cursor-pointer border-2 border-ink bg-white p-1"
        />
        From
        <span className="font-mono text-[11px] font-semibold text-ink/65">
          {background.gradientFrom}
        </span>
      </label>
      <label className="flex items-center gap-2 text-[12px] font-extrabold text-ink">
        <input
          type="color"
          aria-label="Gradient end color"
          value={background.gradientTo}
          onChange={(event) =>
            updateBackground({ gradientTo: event.target.value })
          }
          className="h-10 w-12 cursor-pointer border-2 border-ink bg-white p-1"
        />
        To
        <span className="font-mono text-[11px] font-semibold text-ink/65">
          {background.gradientTo}
        </span>
      </label>
      <div className="sm:col-span-2">
        <label htmlFor="overlay-bg-angle" className="dash-label">
          Gradient angle · {background.gradientAngle}°
        </label>
        <input
          id="overlay-bg-angle"
          type="range"
          min={0}
          max={360}
          step={5}
          value={background.gradientAngle}
          onChange={(event) =>
            updateBackground({
              gradientAngle: Number(event.target.value),
            })
          }
          className="w-full accent-[#0b1324]"
        />
      </div>
    </div>
  );
}
