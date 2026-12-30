'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';

export function SolidBackgroundControls({
  background,
  updateBackground,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  return (
    <div className="mt-3 flex flex-wrap items-center gap-3 border-2 border-ink/10 bg-mist p-3">
      <label className="flex items-center gap-2 text-[12px] font-extrabold text-ink">
        <input
          type="color"
          aria-label="Solid background color"
          value={background.color}
          onChange={(event) => updateBackground({ color: event.target.value })}
          className="h-10 w-12 cursor-pointer border-2 border-ink bg-white p-1"
        />
        Solid color
      </label>
      <span className="font-mono text-[12px] font-semibold text-ink/65">
        {background.color}
      </span>
    </div>
  );
}
