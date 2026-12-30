'use client';

import Image from 'next/image';
import { memo, useEffect, useState, type RefObject } from 'react';
import { useBoltEngine } from '@/app/(marketing)/_components/three/useBoltEngine';
import { localAssetUrl } from '@/shared/lib/assets';
import { cx } from '@/shared/lib/cx';
import type { Character } from '../../(dashboard)/_lib/types';

export interface OverlayCharacterHandle {
  readonly play: (clip: string) => void;
}

interface OverlayCharacterProps {
  readonly character: Character;
  readonly controllerRef: RefObject<OverlayCharacterHandle | null>;
  readonly onClipFinished?: (clip: string) => void;
  readonly onClipsChange?: (clips: readonly string[]) => void;
}

/**
 * Live 3D character for the overlay. Loads whatever GLB model_url points to,
 * discovers its animation clips and plays arbitrary clip names on demand.
 */
function OverlayCharacterInner({
  character,
  controllerRef,
  onClipFinished,
  onClipsChange,
}: OverlayCharacterProps) {
  const preview = localAssetUrl(
    character.preview_url,
    '/characters/bolt-cutout.webp',
  );
  const isPhoto = preview.startsWith('data:');
  const [clip, setClip] = useState<string>('idle');
  const { containerRef, ready, failed, clips, play } = useBoltEngine<string>({
    variant: 'studio',
    modelUrl: localAssetUrl(character.model_url, '/characters/bolt.glb'),
    greet: false,
    tilt: true,
    rootMargin: '0px',
    eager: true,
    canvasClassName: 'obs-character-3d__canvas',
    onClipChange: setClip,
    onClipFinished,
  });

  useEffect(() => {
    controllerRef.current = { play };
    return () => {
      controllerRef.current = null;
    };
  }, [controllerRef, play]);

  useEffect(() => {
    onClipsChange?.(clips);
  }, [clips, onClipsChange]);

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
