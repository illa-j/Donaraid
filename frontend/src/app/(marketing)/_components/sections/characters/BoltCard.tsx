'use client';

import Image from 'next/image';
import { useCallback, useState } from 'react';
import { cx } from '@/shared/lib/cx';
import {
  BOLT_CLIP_LABELS,
  BOLT_EXTRA_ACTIONS,
  BOLT_GIFT_ACTIONS,
} from '../../data/characters';
import type { BoltClipId } from '../../three/bolt-types';
import { useBoltEngine } from '../../three/useBoltEngine';
import { PixelIcon } from '../../ui/PixelIcon';
import './bolt-card.css';

type StageStatus = 'loading' | 'ready' | 'error';

/**
 * Ready-made preset "BOLT": an interactive 3D stage plus controls that play
 * any of the 14 baked animations. Loading and no-WebGL states show a static
 * still of the same pose behind the canvas.
 */
export function BoltCard() {
  const [current, setCurrent] = useState<BoltClipId>('idle');

  const { containerRef, ready, failed, play } = useBoltEngine<BoltClipId>({
    variant: 'studio',
    greet: true,
    tilt: true,
    canvasClassName: 'bolt-stage__canvas',
    onClipChange: setCurrent,
  });

  const handlePlay = useCallback(
    (clip: BoltClipId) => {
      setCurrent(clip);
      play(clip);
    },
    [play],
  );

  const interactive = !failed;
  const status: StageStatus = failed ? 'error' : ready ? 'ready' : 'loading';

  return (
    <article className="flex h-full flex-col overflow-hidden border-2 border-ink bg-white text-ink shadow-[8px_8px_0_0_#3ef2c8]">
      {/* Interactive 3D stage */}
      <div
        ref={containerRef}
        className="bolt-stage relative aspect-[4/3] w-full overflow-hidden border-b-2 border-ink"
        data-status={status}
      >
        {/* Static still of the same pose: shown while 3D loads and if WebGL is unavailable. */}
        <Image
          src="/characters/bolt-stage.webp"
          alt="Bolt, a ready-made 3D robot character"
          width={978}
          height={730}
          loading="lazy"
          draggable={false}
          className="bolt-stage__fallback"
        />

        <span className="pointer-events-none absolute top-3 left-3 z-20 border-2 border-ink bg-ink px-2 py-1.5 font-pixel text-[8px] leading-none text-white">
          PRESET 01
        </span>
        <span className="pointer-events-none absolute top-3 right-3 z-20 border-2 border-ink bg-mint px-2 py-1.5 font-pixel text-[8px] leading-none text-ink">
          3D · 14 MOVES
        </span>

        <span className="bolt-now" aria-hidden="true">
          <span className="bolt-now__dot" />
          {status === 'loading'
            ? 'LOADING 3D'
            : status === 'error'
              ? 'STATIC PREVIEW'
              : BOLT_CLIP_LABELS[current]}
        </span>
      </div>

      {/* Info + controls */}
      <div className="flex flex-1 flex-col p-5 sm:p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="font-pixel text-[20px] leading-none text-ink">
              BOLT
            </h3>
            <p className="mt-3 text-[14.5px] leading-relaxed text-ink/65">
              The friendly studio robot. Waves hello, hypes chat and turns every
              gift into a tiny show.
            </p>
          </div>
          <span className="hidden shrink-0 border-2 border-ink bg-mist px-2 py-1.5 font-pixel text-[7px] leading-none text-ink/60 sm:block">
            CAST 01
          </span>
        </div>

        <div className="mt-6 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
          <p className="font-pixel text-[7px] leading-none tracking-[0.08em] text-ink/65">
            ANIMATION PACK INCLUDED
          </p>
          <p className="font-pixel text-[6px] leading-none text-ink/65">
            TAP TO PLAY
          </p>
        </div>

        <div className="mt-3 grid grid-cols-5 gap-1.5">
          {BOLT_GIFT_ACTIONS.map((action) => {
            const active = interactive && current === action.clip;
            return (
              <button
                key={action.clip}
                type="button"
                className={cx('bolt-action', active && 'is-active')}
                aria-pressed={active}
                aria-label={`Play ${action.aria}`}
                disabled={!interactive}
                onClick={() => handlePlay(action.clip)}
              >
                <PixelIcon name={action.icon} size={20} />
                <span className="bolt-action__label">{action.label}</span>
              </button>
            );
          })}
        </div>

        <div className="mt-5">
          <p className="font-pixel text-[7px] leading-none tracking-[0.08em] text-ink/65">
            MORE MOVES
          </p>
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {BOLT_EXTRA_ACTIONS.map((action) => {
              const active = interactive && current === action.clip;
              return (
                <button
                  key={action.clip}
                  type="button"
                  className={cx('bolt-chip', active && 'is-active')}
                  aria-pressed={active}
                  aria-label={`Play ${action.label}`}
                  disabled={!interactive}
                  onClick={() => handlePlay(action.clip)}
                >
                  {action.label}
                </button>
              );
            })}
          </div>
        </div>

        <p className="mt-5 text-[12px] leading-relaxed text-ink/65">
          One compact 3D model, fourteen animations — every move plays right
          here. More ready-made characters are on the way, or generate yours
          from scratch in the Character Lab.
        </p>

        <p className="sr-only" role="status" aria-live="polite">
          {ready ? `Now playing: ${BOLT_CLIP_LABELS[current]}` : ''}
        </p>
      </div>
    </article>
  );
}
