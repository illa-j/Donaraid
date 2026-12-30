'use client';

import Image from 'next/image';
import { memo, useEffect, useState, type RefObject } from 'react';
import { useBoltEngine } from '@/app/(marketing)/_components/three/useBoltEngine';
import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import { localAssetUrl } from '@/shared/lib/assets';
import { cx } from '@/shared/lib/cx';
import type { Character } from '../../(dashboard)/_lib/types';

export interface OverlayCharacterHandle {
  readonly play: (clip: BoltClipId) => void;
}

interface OverlayCharacterProps {
  readonly character: Character;
  readonly controllerRef: RefObject<OverlayCharacterHandle | null>;
}

/**
 * Live 3D character for the overlay. Idles with the model's baked idle clip,
 * plays trigger animations / preview clips on demand, and falls back to the
 * static preview image while the GLB loads or when WebGL is unavailable.
 */
function OverlayCharacterInner({
  character,
  controllerRef,
}: OverlayCharacterProps) {
  const preview = localAssetUrl(
    character.preview_url,
    '/characters/bolt-cutout.webp',
  );
  const isPhoto = preview.startsWith('data:');
  const [clip, setClip] = useState<BoltClipId>('idle');
  const { containerRef, ready, failed, play } = useBoltEngine({
    variant: 'studio',
    modelUrl: localAssetUrl(character.model_url, '/characters/bolt.glb'),
    greet: false,
    tilt: true,
    rootMargin: '0px',
    eager: true,
    canvasClassName: 'obs-character-3d__canvas',
    onClipChange: setClip,
  });

  useEffect(() => {
    controllerRef.current = { play };
    return () => {
      controllerRef.current = null;
    };
  }, [controllerRef, play]);

  return (
    <div
      ref={containerRef}
      className={cx('obs-character-3d', isPhoto && 'obs-character-3d--photo')}
      data-ready={ready}
      data-state={failed ? 'error' : ready ? 'ready' : 'loading'}
      data-clip={clip}
      role="img"
      aria-label={`${character.name}, 3D character`}
    >
      <Image
        src={preview}
        alt=""
        aria-hidden="true"
        fill
        unoptimized
        draggable={false}
        sizes="(max-width: 700px) 60vw, 480px"
        className="obs-character-3d__fallback"
      />
    </div>
  );
}

export const OverlayCharacter = memo(OverlayCharacterInner);
