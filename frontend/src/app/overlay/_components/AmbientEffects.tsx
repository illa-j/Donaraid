'use client';

import { memo, useEffect, useMemo, useRef } from 'react';
import type { AmbientEffectId, EffectIntensity } from '../_lib/scene-config';
import {
  buildSeeds,
  drawAmbientFrame,
  isCanvasEffect,
} from './ambient-effects';
import {
  intensityFactor,
  prefersReducedMotion,
  prepareCanvas,
} from './fx-utils';

interface AmbientEffectsProps {
  readonly effects: readonly AmbientEffectId[];
  readonly intensity: EffectIntensity;
  readonly accent: string;
}

function AmbientEffectsInner({
  effects,
  intensity,
  accent,
}: AmbientEffectsProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const canvasEffects = useMemo(
    () => effects.filter(isCanvasEffect),
    [effects],
  );
  const canvasKey = canvasEffects.join(',');
  const factor = intensityFactor(intensity);
  const seeds = useMemo(
    () => buildSeeds(canvasEffects, factor),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [canvasKey, factor],
  );

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || canvasEffects.length === 0) return;
    const reduced = prefersReducedMotion();
    let raf = 0;
    let stopped = false;
    let lastFrame = 0;

    const renderFrame = (timeMs: number) => {
      const frame = prepareCanvas(canvas);
      if (!frame) return;
      frame.ctx.clearRect(0, 0, frame.width, frame.height);
      drawAmbientFrame(
        frame.ctx,
        frame.width,
        frame.height,
        timeMs / 1000,
        canvasEffects,
        seeds,
        accent,
      );
    };
    const staticDraw = () => renderFrame(0);
    const tick = (timeMs: number) => {
      if (stopped) return;
      raf = window.requestAnimationFrame(tick);
      if (document.hidden) return;
      if (timeMs - lastFrame < 32) return;
      lastFrame = timeMs;
      renderFrame(timeMs);
    };
    if (reduced) staticDraw();
    else raf = window.requestAnimationFrame(tick);

    const observer = new ResizeObserver(() => {
      if (reduced) staticDraw();
      else lastFrame = 0;
    });
    if (canvas.parentElement) observer.observe(canvas.parentElement);
    return () => {
      stopped = true;
      window.cancelAnimationFrame(raf);
      observer.disconnect();
    };
  }, [canvasEffects, seeds, accent]);

  const hasCanvas = canvasEffects.length > 0;
  return (
    <>
      {hasCanvas ? (
        <canvas
          ref={canvasRef}
          className="obs-ambient-canvas"
          aria-hidden="true"
        />
      ) : null}
      {effects.includes('scanlines') ? (
        <div className="obs-fx-layer obs-fx-scanlines" aria-hidden="true" />
      ) : null}
      {effects.includes('light-rays') ? (
        <div className="obs-fx-layer obs-fx-rays" aria-hidden="true" />
      ) : null}
      {effects.includes('glow-pulse') ? (
        <div className="obs-fx-layer obs-fx-glow" aria-hidden="true" />
      ) : null}
    </>
  );
}

export const AmbientEffects = memo(AmbientEffectsInner);
