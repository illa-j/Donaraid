'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { BackgroundModePicker } from './background/BackgroundModePicker';
import { GradientBackgroundControls } from './background/GradientBackgroundControls';
import { ImageBackgroundControls } from './background/ImageBackgroundControls';
import { SolidBackgroundControls } from './background/SolidBackgroundControls';
import { VideoBackgroundControls } from './background/VideoBackgroundControls';

interface BackgroundCustomControlsProps {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
  readonly uploadedImage: boolean;
  readonly uploadedVideo: boolean;
  readonly imageUrlInvalid: boolean;
  readonly videoUrlInvalid: boolean;
  readonly handleRemoveVideo: () => void;
}

export function BackgroundCustomControls({
  background,
  updateBackground,
  uploadedImage,
  uploadedVideo,
  imageUrlInvalid,
  videoUrlInvalid,
  handleRemoveVideo,
}: BackgroundCustomControlsProps) {
  return (
    <div className="mt-4">
      <p className="dash-label">Custom background</p>
      <p className="mb-2 text-[12px] leading-relaxed font-medium text-ink/65">
        Choose a type, then configure colours, URL or fit below. Uploading a
        file switches to Image or Video automatically.
      </p>
      <BackgroundModePicker
        background={background}
        updateBackground={updateBackground}
      />
      {background.mode === 'solid' ? (
        <SolidBackgroundControls
          background={background}
          updateBackground={updateBackground}
        />
      ) : null}
      {background.mode === 'gradient' ? (
        <GradientBackgroundControls
          background={background}
          updateBackground={updateBackground}
        />
      ) : null}
      {background.mode === 'image' ? (
        <ImageBackgroundControls
          background={background}
          updateBackground={updateBackground}
          uploadedImage={uploadedImage}
          imageUrlInvalid={imageUrlInvalid}
        />
      ) : null}
      {background.mode === 'video' ? (
        <VideoBackgroundControls
          background={background}
          updateBackground={updateBackground}
          uploadedVideo={uploadedVideo}
          videoUrlInvalid={videoUrlInvalid}
          handleRemoveVideo={handleRemoveVideo}
        />
      ) : null}
    </div>
  );
}
