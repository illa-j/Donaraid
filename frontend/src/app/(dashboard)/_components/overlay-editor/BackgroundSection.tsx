'use client';

import { memo } from 'react';
import { backgroundLabel } from '@/app/overlay/_lib/scene-config';
import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { BackgroundCustomControls } from './BackgroundCustomControls';
import { BackgroundDropzone } from './BackgroundDropzone';
import { BackgroundPresets } from './BackgroundPresets';
import { BackgroundSliders } from './BackgroundSliders';
import { releaseIdbMedia } from './editor-utils';

function BackgroundSectionInner({
  overlayId,
  background,
  updateBackground,
}: {
  readonly overlayId: string;
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  const uploadedImage = background.imageUrl.startsWith('data:image/');
  const rawImageUrl = background.imageUrl.trim();
  const imageUrlInvalid =
    !uploadedImage &&
    rawImageUrl.length > 7 &&
    !/^https:\/\//i.test(rawImageUrl);
  const uploadedVideo = background.videoUrl.startsWith('idb://');
  const rawVideoUrl = background.videoUrl.trim();
  const videoUrlInvalid =
    !uploadedVideo &&
    rawVideoUrl.length > 7 &&
    !/^https:\/\//i.test(rawVideoUrl);
  const handleRemoveVideo = () => {
    releaseIdbMedia(background.videoUrl);
    updateBackground({ videoUrl: '' });
  };

  return (
    <section
      aria-labelledby="overlay-background-heading"
      className="border-t-2 border-dashed border-ink/10 pt-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3
          id="overlay-background-heading"
          className="text-[18px] font-extrabold text-ink"
        >
          Background
        </h3>
        <span className="dash-badge dash-badge--neutral">
          {backgroundLabel(background)}
        </span>
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        <strong className="font-extrabold text-ink">What it is:</strong> what
        sits behind your character. Keep{' '}
        <strong className="font-extrabold text-ink">Transparent</strong> for OBS
        if the stream itself should show through, or pick a preset, colour,
        gradient, uploaded image/video for a full backdrop.
      </p>
      <BackgroundDropzone
        overlayId={overlayId}
        background={background}
        updateBackground={updateBackground}
      />
      <BackgroundPresets
        background={background}
        updateBackground={updateBackground}
      />
      <BackgroundCustomControls
        background={background}
        updateBackground={updateBackground}
        uploadedImage={uploadedImage}
        uploadedVideo={uploadedVideo}
        imageUrlInvalid={imageUrlInvalid}
        videoUrlInvalid={videoUrlInvalid}
        handleRemoveVideo={handleRemoveVideo}
      />
      <BackgroundSliders
        background={background}
        updateBackground={updateBackground}
      />
    </section>
  );
}

export const BackgroundSection = memo(BackgroundSectionInner);
