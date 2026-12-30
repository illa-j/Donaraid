'use client';

import { memo } from 'react';
import { SCENE_THEMES, type SceneTheme } from '@/app/overlay/_lib/scene-config';
import { themeSwatchStyle } from './editor-utils';

function ThemesSectionInner({
  onApplyTheme,
}: {
  readonly onApplyTheme: (theme: SceneTheme) => void;
}) {
  return (
    <section aria-labelledby="overlay-themes-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-themes-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Quick themes
        </h3>
        <span className="dash-badge dash-badge--neutral">
          {SCENE_THEMES.length} ready-made
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> a
        complete ready-made look. One click sets background, ambient effects,
        accent and event reactions. Per-trigger overrides are cleared; your
        layout and custom CSS stay untouched.
      </p>
      <div className="mt-3 grid grid-cols-2 gap-2 xl:grid-cols-3 2xl:grid-cols-4">
        {SCENE_THEMES.map((theme) => (
          <button
            key={theme.id}
            type="button"
            onClick={() => onApplyTheme(theme)}
            className="group flex flex-col overflow-hidden border-2 border-ink bg-white text-left shadow-[2px_2px_0_#0b1324] transition-transform hover:-translate-y-0.5"
          >
            <span
              className="block aspect-[16/9] w-full border-b-2 border-ink"
              style={themeSwatchStyle(theme)}
              aria-hidden="true"
            />
            <span className="block px-2 py-1.5">
              <span className="block text-[12px] leading-tight font-extrabold text-ink">
                {theme.label}
              </span>
              <span className="mt-0.5 block text-[11px] leading-snug font-medium text-ink/65">
                {theme.description}
              </span>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}

export const ThemesSection = memo(ThemesSectionInner);
