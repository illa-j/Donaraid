'use client';

import { memo } from 'react';
import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import { OVERLAY_ANIMATION_CLIPS } from '@/app/overlay/_lib/animation-clips';
import { DashIcon } from '../DashIcon';
import type { PreviewController } from './usePreviewController';

function PreviewAnimationSectionInner({
  overlayId,
  preview,
}: {
  readonly overlayId: string;
  readonly preview: PreviewController;
}) {
  const { previewClip, setPreviewClip, sendPreviewClip } = preview;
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
          {OVERLAY_ANIMATION_CLIPS.length} 3D clips
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> plays a
        baked 3D clip directly on the character in the preview — handy for
        checking animations before assigning them to a trigger. Triggers choose
        their clip through the Animation field.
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
            const clip = event.target.value as BoltClipId;
            setPreviewClip(clip);
            sendPreviewClip(clip);
          }}
        >
          {OVERLAY_ANIMATION_CLIPS.map((clip) => (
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
