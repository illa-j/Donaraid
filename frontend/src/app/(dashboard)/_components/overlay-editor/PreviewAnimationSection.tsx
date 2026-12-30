'use client';

import { memo } from 'react';
import { DashIcon } from '../DashIcon';
import type { PreviewController } from './usePreviewController';

function PreviewAnimationSectionInner({
  overlayId,
  preview,
}: {
  readonly overlayId: string;
  readonly preview: PreviewController;
}) {
  const { previewClip, setPreviewClip, sendPreviewClip, previewClips } =
    preview;
  return (
    <section
      aria-labelledby="overlay-preview-animation-heading"
      className="border-2 border-ink/20 bg-white p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-preview-animation-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Preview animation
        </h3>
        <span className="dash-badge dash-badge--neutral">
          {previewClips.length} 3D clip{previewClips.length === 1 ? '' : 's'}
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> plays a
        clip by name directly on the character in the preview. Clips come from
        this character&apos;s generated animations; the built-in Bolt clip list
        is only a fallback when there are none.
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <label
          htmlFor={`overlay-preview-clip-${overlayId}`}
          className="sr-only"
        >
          Preview animation clip
        </label>
        <select
          id={`overlay-preview-clip-${overlayId}`}
          className="dash-select min-w-0 flex-1"
          value={previewClip}
          onChange={(event) => {
            const clip = event.target.value;
            setPreviewClip(clip);
            sendPreviewClip(clip);
          }}
        >
          {previewClips.map((clip) => (
            <option key={clip.id} value={clip.id}>
              {clip.label}
            </option>
          ))}
        </select>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm flex-none"
          onClick={() => sendPreviewClip(previewClip)}
        >
          <DashIcon name="animations" size={14} />
          Play
        </button>
      </div>
    </section>
  );
}

export const PreviewAnimationSection = memo(PreviewAnimationSectionInner);
