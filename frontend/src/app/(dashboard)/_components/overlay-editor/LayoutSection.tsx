'use client';

import { memo } from 'react';
import type { OverlayLayoutSettings } from '@/app/overlay/_lib/scene-config';

function LayoutSectionInner({
  layout,
  updateLayout,
}: {
  readonly layout: OverlayLayoutSettings;
  readonly updateLayout: (patch: Partial<OverlayLayoutSettings>) => void;
}) {
  return (
    <section
      aria-labelledby="overlay-layout-heading"
      className="border-t-2 border-dashed border-ink/10 pt-5"
    >
      <h3
        id="overlay-layout-heading"
        className="text-[18px] font-extrabold text-ink"
      >
        Character &amp; bubble layout
      </h3>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> where
        the character and speech bubble sit on the canvas. Offsets are measured
        in scene units — positive X moves right, positive Y moves down. Hide the
        character for a bubble/effect-only overlay, or hide the bubble for a
        pure character scene.
      </p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <label className="flex cursor-pointer items-center gap-2.5 border-2 border-ink/15 bg-mist px-3 py-2.5 text-[13px] font-bold text-ink">
          <input
            type="checkbox"
            checked={layout.showCharacter}
            onChange={(event) =>
              updateLayout({ showCharacter: event.target.checked })
            }
            className="h-4 w-4 accent-[#0b1324]"
          />
          Show character
        </label>
        <label className="flex cursor-pointer items-center gap-2.5 border-2 border-ink/15 bg-mist px-3 py-2.5 text-[13px] font-bold text-ink">
          <input
            type="checkbox"
            checked={layout.showBubble}
            onChange={(event) =>
              updateLayout({ showBubble: event.target.checked })
            }
            className="h-4 w-4 accent-[#0b1324]"
          />
          Show speech bubble &amp; chips
        </label>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="overlay-char-scale" className="dash-label">
            Character size · {Math.round(layout.characterScale * 100)}%
          </label>
          <input
            id="overlay-char-scale"
            type="range"
            min={60}
            max={150}
            step={5}
            value={Math.round(layout.characterScale * 100)}
            onChange={(event) =>
              updateLayout({
                characterScale: Number(event.target.value) / 100,
              })
            }
            className="w-full accent-[#0b1324]"
          />
        </div>
        <div>
          <label htmlFor="overlay-bubble-scale" className="dash-label">
            Bubble size · {Math.round(layout.bubbleScale * 100)}%
          </label>
          <input
            id="overlay-bubble-scale"
            type="range"
            min={80}
            max={140}
            step={5}
            value={Math.round(layout.bubbleScale * 100)}
            onChange={(event) =>
              updateLayout({
                bubbleScale: Number(event.target.value) / 100,
              })
            }
            className="w-full accent-[#0b1324]"
          />
        </div>
        <div>
          <label htmlFor="overlay-char-x" className="dash-label">
            Horizontal offset · {layout.characterX > 0 ? '+' : ''}
            {layout.characterX}
          </label>
          <input
            id="overlay-char-x"
            type="range"
            min={-25}
            max={25}
            step={1}
            value={layout.characterX}
            onChange={(event) =>
              updateLayout({ characterX: Number(event.target.value) })
            }
            className="w-full accent-[#0b1324]"
          />
        </div>
        <div>
          <label htmlFor="overlay-char-y" className="dash-label">
            Vertical offset · {layout.characterY > 0 ? '+' : ''}
            {layout.characterY}
          </label>
          <input
            id="overlay-char-y"
            type="range"
            min={-15}
            max={25}
            step={1}
            value={layout.characterY}
            onChange={(event) =>
              updateLayout({ characterY: Number(event.target.value) })
            }
            className="w-full accent-[#0b1324]"
          />
        </div>
        <div className="sm:col-span-2 sm:max-w-[260px]">
          <label htmlFor="overlay-bubble-position" className="dash-label">
            Bubble position
          </label>
          <select
            id="overlay-bubble-position"
            className="dash-select"
            value={layout.bubblePosition}
            onChange={(event) =>
              updateLayout({
                bubblePosition:
                  event.target.value === 'below' ? 'below' : 'above',
              })
            }
          >
            <option value="above">Above character</option>
            <option value="below">Below character</option>
          </select>
        </div>
      </div>
    </section>
  );
}

export const LayoutSection = memo(LayoutSectionInner);
