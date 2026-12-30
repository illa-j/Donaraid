'use client';

import Image from 'next/image';
import { localAssetUrl } from '@/shared/lib/assets';
import { cx } from '@/shared/lib/cx';
import { useBoltEngine } from '@/app/(marketing)/_components/three/useBoltEngine';
import type { BoltVariant } from '@/app/(marketing)/_components/three/bolt-types';

const DEFAULT_MODEL_URL = '/characters/bolt.glb';
const FALLBACK_PREVIEW = '/characters/bolt-cutout.webp';

interface CharacterModelPreviewProps {
  readonly name: string;
  readonly modelUrl: string;
  readonly previewUrl: string | null;
  /** `card` = 30 fps studio stage for grid cards, `studio` = full quality. */
  readonly variant?: Extract<BoltVariant, 'card' | 'studio'>;
  /** Boot WebGL on mount instead of waiting for the viewport observer. */
  readonly eager?: boolean;
  /** Wave hello shortly after the first frame is ready. */
  readonly greet?: boolean;
  readonly className?: string;
  readonly priority?: boolean;
}

/**
 * Live Three.js preview of a character's GLB model. Mounts right away, keeps
 * the static preview visible while the engine boots (or if WebGL fails) and
 * disposes far-offscreen contexts through `useBoltEngine`.
 */
export function CharacterModelPreview({
  name,
  modelUrl,
  previewUrl,
  variant = 'card',
  eager = false,
  greet = false,
  className,
  priority = false,
}: CharacterModelPreviewProps) {
  const fallbackSrc = localAssetUrl(previewUrl, FALLBACK_PREVIEW);
  const isPhoto = fallbackSrc.startsWith('data:');
  const { containerRef, ready, failed } = useBoltEngine({
    variant,
    modelUrl: localAssetUrl(modelUrl, DEFAULT_MODEL_URL),
    greet,
    tilt: true,
    rootMargin: '480px 0px',
    eager,
    canvasClassName: 'dash-model__canvas',
  });
  const status = failed ? 'error' : ready ? 'ready' : 'loading';

  return (
    <div
      ref={containerRef}
      data-state={status}
      role="img"
      aria-label={`${name} — 3D model`}
      className={cx('dash-model', isPhoto && 'dash-model--photo', className)}
    >
      <Image
        src={fallbackSrc}
        alt=""
        aria-hidden="true"
        fill
        unoptimized
        priority={priority}
        draggable={false}
        sizes="(min-width: 1280px) 380px, (min-width: 640px) 50vw, 100vw"
        className="dash-model__fallback"
      />
      <span className="dash-model__status" aria-hidden="true">
        {failed ? 'Static preview' : ready ? '3D' : 'Loading 3D…'}
      </span>
    </div>
  );
}
