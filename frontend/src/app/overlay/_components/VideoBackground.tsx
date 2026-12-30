'use client';

import { memo, useEffect, useRef, useState } from 'react';
import { loadMediaBlob } from '../_lib/media-store';
import type { OverlayBackgroundSettings } from '../_lib/scene-config';

interface LoadedVideo {
  readonly assetId: string;
  readonly src: string | null;
  readonly failed: boolean;
}

/**
 * Video background layer. Supports direct https:// URLs and locally uploaded
 * videos stored in IndexedDB (`idb://<assetId>`). Always muted + inline so it
 * can autoplay in browsers, OBS and the preview iframe.
 */
function VideoBackgroundInner({
  background,
}: {
  readonly background: OverlayBackgroundSettings;
}) {
  const trimmed = background.videoUrl.trim();
  const isLocal = trimmed.startsWith('idb://');
  const assetId = isLocal ? trimmed.slice('idb://'.length) : '';
  const directSrc = !isLocal && /^https:\/\//i.test(trimmed) ? trimmed : null;
  const [loaded, setLoaded] = useState<LoadedVideo>({
    assetId: '',
    src: null,
    failed: false,
  });
  const [directFailed, setDirectFailed] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (!assetId) return;
    let cancelled = false;
    let objectUrl: string | null = null;
    loadMediaBlob(assetId)
      .then((blob) => {
        if (cancelled) return;
        if (!blob) {
          setLoaded({ assetId, src: null, failed: true });
          return;
        }
        objectUrl = URL.createObjectURL(blob);
        setLoaded({ assetId, src: objectUrl, failed: false });
      })
      .catch(() => {
        if (!cancelled) setLoaded({ assetId, src: null, failed: true });
      });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [assetId]);

  const resolved: LoadedVideo = assetId
    ? loaded.assetId === assetId
      ? loaded
      : { assetId, src: null, failed: false }
    : { assetId: '', src: directSrc, failed: false };
  const src = resolved.src;

  useEffect(() => {
    if (!src) return;
    const video = videoRef.current;
    if (!video) return;
    const attempt = video.play();
    if (attempt && typeof attempt.catch === 'function') {
      attempt.catch(() => {
        // Autoplay may still be blocked until the next user gesture.
      });
    }
  }, [src]);

  if (!src || resolved.failed || (directSrc && directFailed === directSrc)) {
    return null;
  }

  return (
    <video
      ref={videoRef}
      key={src}
      className="obs-bg obs-bg--media obs-bg--video"
      src={src}
      autoPlay
      muted
      loop={background.videoLoop}
      playsInline
      preload="auto"
      aria-hidden="true"
      tabIndex={-1}
      style={{ objectFit: background.videoFit }}
      onError={() => {
        if (assetId) {
          setLoaded({ assetId, src: null, failed: true });
        } else if (directSrc) {
          setDirectFailed(directSrc);
        }
      }}
    />
  );
}

export const VideoBackground = memo(VideoBackgroundInner);
