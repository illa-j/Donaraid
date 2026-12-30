'use client';

import { cx } from '@/shared/lib/cx';
import type { OverlayBackgroundSettings } from '../_lib/scene-config';
import { backgroundPresetFor, backgroundStyleFor } from '../_lib/scene-config';
import { VideoBackground } from './VideoBackground';

export function OverlayBackgroundLayer({
  background,
}: {
  readonly background: OverlayBackgroundSettings;
}) {
  const preset = backgroundPresetFor(background);
  const bgStyle = backgroundStyleFor(background);
  const isVideo = background.mode === 'video';
  const hasVideoSource = isVideo && background.videoUrl.trim() !== '';
  const hasBackground =
    !isVideo &&
    background.mode !== 'transparent' &&
    Object.keys(bgStyle).length > 0;
  const hasDim = background.dim > 0 && (hasBackground || hasVideoSource);

  return (
    <>
      {hasVideoSource ? (
        <VideoBackground background={background} />
      ) : hasBackground ? (
        <div
          className={cx(
            'obs-bg',
            preset?.className,
            background.mode === 'image' && 'obs-bg--image',
          )}
          style={bgStyle}
          aria-hidden="true"
        />
      ) : null}
      {hasDim ? (
        <div
          className="obs-bg-dim"
          style={{
            backgroundColor: `rgba(0, 0, 0, ${background.dim / 100})`,
          }}
          aria-hidden="true"
        />
      ) : null}
    </>
  );
}
