'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';

export function BackgroundSliders({
  background,
  updateBackground,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  return (
    <div className="mt-4 grid gap-4 sm:grid-cols-2">
      <div>
        <label htmlFor="overlay-bg-blur" className="dash-label">
          Image / video blur · {background.blur}
        </label>
        <input
          id="overlay-bg-blur"
          type="range"
          min={0}
          max={20}
          step={1}
          value={background.blur}
          onChange={(event) =>
            updateBackground({ blur: Number(event.target.value) })
          }
          className="w-full accent-[#0b1324]"
        />
        <p className="mt-1 text-[11px] font-medium text-ink/60">
          Softens uploaded or linked image/video backdrops; presets are
          unaffected.
        </p>
      </div>
      <div>
        <label htmlFor="overlay-bg-dim" className="dash-label">
          Darken scene · {background.dim}%
        </label>
        <input
          id="overlay-bg-dim"
          type="range"
          min={0}
          max={70}
          step={5}
          value={background.dim}
          onChange={(event) =>
            updateBackground({ dim: Number(event.target.value) })
          }
          className="w-full accent-[#0b1324]"
        />
        <p className="mt-1 text-[11px] font-medium text-ink/60">
          Darkens any background so the character and speech bubble stay
          readable over busy images or videos.
        </p>
      </div>
    </div>
  );
}
