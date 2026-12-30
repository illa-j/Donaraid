'use client';

import { useEffect, useRef, type KeyboardEvent, type RefObject } from 'react';
import { cx } from '@/shared/lib/cx';
import { BoltFallback } from './BoltFallback';
import { useBoltEngine } from './useBoltEngine';
import type { BoltClipId, BoltPlayOptions } from './bolt-types';

export interface BoltFigureHandle {
  readonly play: (clip: BoltClipId, options?: BoltPlayOptions) => void;
  readonly setFacing: (yaw: number, immediate?: boolean) => void;
}

interface BoltFigureProps {
  readonly variant?: 'hero' | 'compact' | 'studio';
  /** Wave hello once when the figure first enters the viewport. */
  readonly greet?: boolean;
  /** Tilt toward the mouse pointer. */
  readonly tilt?: boolean;
  /** When set, clicking (or Enter/Space) plays the next clip in this list. */
  readonly clickClips?: readonly BoltClipId[];
  readonly className?: string;
  readonly ariaLabel?: string;
  /** Decorative figure: hidden from assistive tech and not interactive. */
  readonly decorative?: boolean;
  readonly rootMargin?: string;
  /** Optional imperative handle for triggering clips from a parent. */
  readonly controllerRef?: RefObject<BoltFigureHandle | null>;
  /** Delay engine boot so critical content can paint first. */
  readonly bootDelayMs?: number;
  /** Called once the 3D engine has rendered its first frame. */
  readonly onReady?: () => void;
}

/**
 * A lightweight standalone 3D Bolt: fallback cutout + canvas. The heavy
 * engine boots lazily through `useBoltEngine` when the figure approaches the
 * viewport, and the static cutout covers loading and no-WebGL states.
 */
export function BoltFigure({
  variant = 'compact',
  greet = true,
  tilt = true,
  clickClips,
  className,
  ariaLabel = 'Bolt, the 3D Donaraid robot',
  decorative = false,
  rootMargin = '260px 0px',
  controllerRef,
  bootDelayMs = 0,
  onReady,
}: BoltFigureProps) {
  const { containerRef, ready, failed, play, setFacing } =
    useBoltEngine<BoltClipId>({
      variant,
      greet,
      tilt,
      rootMargin,
      canvasClassName: 'bolt-figure__canvas',
      bootDelayMs,
      onReady,
    });
  const clickIndexRef = useRef(0);

  useEffect(() => {
    if (!controllerRef) return;
    controllerRef.current = { play, setFacing };
    return () => {
      controllerRef.current = null;
    };
  }, [controllerRef, play, setFacing]);

  const clickable =
    Boolean(clickClips && clickClips.length > 0) && !decorative && !failed;

  const activate = () => {
    if (!clickable || !clickClips || clickClips.length === 0) return;
    const clip = clickClips[clickIndexRef.current % clickClips.length];
    clickIndexRef.current += 1;
    if (clip) play(clip);
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (!clickable) return;
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      activate();
    }
  };

  return (
    <div
      ref={containerRef}
      className={cx(
        'bolt-figure',
        clickable && 'bolt-figure--clickable',
        className,
      )}
      data-variant={variant}
      data-ready={ready}
      data-state={failed ? 'error' : ready ? 'ready' : 'loading'}
      onClick={clickable ? activate : undefined}
      onKeyDown={clickable ? handleKeyDown : undefined}
      role={decorative ? undefined : clickable ? 'button' : 'img'}
      tabIndex={clickable ? 0 : undefined}
      aria-hidden={decorative ? true : undefined}
      aria-label={decorative ? undefined : ariaLabel}
    >
      <BoltFallback
        priority={variant === 'hero'}
        className="bolt-figure__fallback"
      />
    </div>
  );
}
