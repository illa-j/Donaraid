import type { EffectIntensity } from '../_lib/scene-config';

export const FX_PALETTE = [
  '#ffd23f',
  '#ff4d7d',
  '#7dd3fc',
  '#a78bfa',
  '#ffffff',
] as const;

export function parseHexColor(hex: string): [number, number, number] {
  const value = hex.trim().replace('#', '');
  const expanded =
    value.length === 3
      ? value
          .split('')
          .map((char) => char + char)
          .join('')
      : value;
  if (!/^[0-9a-f]{6}$/i.test(expanded)) return [62, 242, 200];
  return [
    parseInt(expanded.slice(0, 2), 16),
    parseInt(expanded.slice(2, 4), 16),
    parseInt(expanded.slice(4, 6), 16),
  ];
}

export function withAlpha(hex: string, alpha: number): string {
  const [r, g, b] = parseHexColor(hex);
  const clamped = Math.max(0, Math.min(1, alpha));
  return `rgba(${r}, ${g}, ${b}, ${clamped.toFixed(3)})`;
}

export function intensityFactor(intensity: EffectIntensity): number {
  if (intensity === 'low') return 0.6;
  if (intensity === 'high') return 1.55;
  return 1;
}

export function prefersReducedMotion(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}

export interface CanvasFrame {
  readonly ctx: CanvasRenderingContext2D;
  readonly width: number;
  readonly height: number;
}

/** Sizes the canvas backing store to its parent at capped DPR. */
export function prepareCanvas(canvas: HTMLCanvasElement): CanvasFrame | null {
  const parent = canvas.parentElement;
  if (!parent) return null;
  const width = Math.max(1, parent.clientWidth);
  const height = Math.max(1, parent.clientHeight);
  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  const targetWidth = Math.round(width * dpr);
  const targetHeight = Math.round(height * dpr);
  if (canvas.width !== targetWidth || canvas.height !== targetHeight) {
    canvas.width = targetWidth;
    canvas.height = targetHeight;
  }
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, width, height };
}

export function drawHeart(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  size: number,
): void {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size, size);
  ctx.beginPath();
  ctx.moveTo(0, 0.32);
  ctx.bezierCurveTo(-0.95, -0.3, -0.5, -1.02, 0, -0.48);
  ctx.bezierCurveTo(0.5, -1.02, 0.95, -0.3, 0, 0.32);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

export function randomBetween(min: number, max: number): number {
  return min + Math.random() * (max - min);
}
