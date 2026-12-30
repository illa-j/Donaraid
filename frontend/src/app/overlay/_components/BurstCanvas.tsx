'use client';

import { useEffect, useRef } from 'react';
import type { EffectIntensity } from '../_lib/scene-config';
import {
  BURST_DURATION,
  createParticles,
  drawParticles,
  type BurstKind,
  type BurstParticle,
} from './burst-particles';
import {
  intensityFactor,
  prefersReducedMotion,
  prepareCanvas,
} from './fx-utils';

export function BurstCanvas({
  kind,
  accent,
  intensity,
}: {
  readonly kind: BurstKind;
  readonly accent: string;
  readonly intensity: EffectIntensity;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (prefersReducedMotion()) return;
    const factor = intensityFactor(intensity);
    const duration = BURST_DURATION[kind];
    let particles: BurstParticle[] | null = null;
    let stopped = false;
    let raf = 0;
    let start = 0;

    const tick = (now: number) => {
      if (stopped) return;
      if (!start) start = now;
      const frame = prepareCanvas(canvas);
      if (!frame) {
        raf = window.requestAnimationFrame(tick);
        return;
      }
      const { ctx, width, height } = frame;
      const unit = Math.min(width, height) / 100;
      if (!particles) {
        particles = createParticles(
          kind,
          accent,
          factor,
          width / unit,
          height / unit,
        );
      }
      const elapsed = (now - start) / 1000;
      ctx.clearRect(0, 0, width, height);
      if (elapsed >= duration) return;
      drawParticles(ctx, kind, particles, elapsed, unit);
      raf = window.requestAnimationFrame(tick);
    };

    raf = window.requestAnimationFrame(tick);
    return () => {
      stopped = true;
      window.cancelAnimationFrame(raf);
    };
  }, [kind, accent, intensity]);

  return (
    <canvas
      ref={canvasRef}
      className="obs-burst-canvas"
      data-burst={kind}
      aria-hidden="true"
    />
  );
}
