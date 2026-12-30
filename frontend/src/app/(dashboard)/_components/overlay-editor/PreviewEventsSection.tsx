'use client';

import { memo } from 'react';
import type { Character } from '../../_lib/types';
import { CustomPreviewEventForm } from './CustomPreviewEventForm';
import { PreviewEventPlatformToggle } from './PreviewEventPlatformToggle';
import { PreviewEventPresets } from './PreviewEventPresets';
import { PreviewNotice } from './PreviewNotice';
import type { PreviewController } from './usePreviewController';

function PreviewEventsSectionInner({
  overlayId,
  character,
  preview,
}: {
  readonly overlayId: string;
  readonly character: Character | undefined;
  readonly preview: PreviewController;
}) {
  const {
    previewPlatform,
    setPreviewPlatform,
    previewNotice,
    setPreviewNotice,
    customEventType,
    setCustomEventType,
    customEventKey,
    setCustomEventKey,
    customActor,
    setCustomActor,
    handlePreviewPreset,
    handleCustomPreview,
  } = preview;
  return (
    <section
      aria-labelledby="overlay-preview-events-heading"
      className="border-2 border-ink/20 bg-white p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-preview-events-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Preview events
        </h3>
        <span className="dash-badge dash-badge--neutral">
          Gift · Follow · Paid follow
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> sends a
        fake stream event only into this preview, so you can watch the whole
        chain: matching trigger → speech bubble → 3D animation → reaction burst.
        It does not touch Live events, queued actions or queue TTLs.
      </p>
      <PreviewEventPlatformToggle
        previewPlatform={previewPlatform}
        character={character}
        setPreviewPlatform={setPreviewPlatform}
        onClearNotice={() => setPreviewNotice(null)}
      />
      <PreviewNotice notice={previewNotice} />
      <PreviewEventPresets
        previewPlatform={previewPlatform}
        onPreviewPreset={handlePreviewPreset}
      />
      <CustomPreviewEventForm
        overlayId={overlayId}
        previewPlatform={previewPlatform}
        customEventType={customEventType}
        setCustomEventType={setCustomEventType}
        customEventKey={customEventKey}
        setCustomEventKey={setCustomEventKey}
        customActor={customActor}
        setCustomActor={setCustomActor}
        previewNotice={previewNotice}
        setPreviewNotice={setPreviewNotice}
        onSendCustomPreview={handleCustomPreview}
      />
    </section>
  );
}

export const PreviewEventsSection = memo(PreviewEventsSectionInner);
