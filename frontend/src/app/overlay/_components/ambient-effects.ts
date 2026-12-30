import type { AmbientEffectId } from '../_lib/scene-config';
import { FX_PALETTE, randomBetween } from './fx-utils';
import {
  drawBokeh,
  drawBubbles,
  drawConfettiRain,
  drawFireflies,
  drawHearts,
  drawMatrix,
  drawSnow,
  drawSparkles,
  drawStars,
  type Seed,
} from './ambient-drawers';

type SeedMap = Partial<Record<CanvasEffectId, Seed[]>>;

export type CanvasEffectId =
  | 'sparkles'
  | 'stars'
  | 'bokeh'
  | 'confetti-rain'
  | 'fireflies'
  | 'snow'
  | 'hearts'
  | 'bubbles'
  | 'matrix';

export const CANVAS_EFFECTS: readonly CanvasEffectId[] = [
  'sparkles',
  'stars',
  'bokeh',
  'confetti-rain',
  'fireflies',
  'snow',
  'hearts',
  'bubbles',
  'matrix',
];

export const BASE_COUNTS: Record<CanvasEffectId, number> = {
  sparkles: 26,
  stars: 58,
  bokeh: 14,
  'confetti-rain': 36,
  fireflies: 24,
  snow: 52,
  hearts: 18,
  bubbles: 22,
  matrix: 18,
};

export function isCanvasEffect(id: AmbientEffectId): id is CanvasEffectId {
  return (CANVAS_EFFECTS as readonly string[]).includes(id);
}

function countFor(id: CanvasEffectId, factor: number): number {
  const base = BASE_COUNTS[id];
  if (id === 'matrix')
    return Math.max(8, Math.round(base * Math.min(1, factor)));
  return Math.max(4, Math.round(base * factor));
}

function makeSeeds(count: number, columns = false): Seed[] {
  return Array.from({ length: count }, (_, index) => ({
    u: columns ? (index + 0.5) / count : randomBetween(0.02, 0.98),
    v: randomBetween(0, 1),
    a: randomBetween(0, 1),
    b: randomBetween(0, 1),
    c: randomBetween(0, 1),
    d: randomBetween(0, 1),
    e: randomBetween(0, 1),
    color: index % FX_PALETTE.length,
  }));
}

export function buildSeeds(
  effects: readonly CanvasEffectId[],
  factor: number,
): SeedMap {
  const map: SeedMap = {};
  for (const id of effects) {
    map[id] = makeSeeds(countFor(id, factor), id === 'matrix');
  }
  return map;
}

export function drawAmbientFrame(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  time: number,
  effects: readonly CanvasEffectId[],
  seeds: SeedMap,
  accent: string,
): void {
  const unit = Math.min(width, height) / 100;
  for (const id of effects) {
    const list = seeds[id];
    if (!list || list.length === 0) continue;
    switch (id) {
      case 'sparkles':
        drawSparkles(ctx, width, height, unit, time, list, accent);
        break;
      case 'stars':
        drawStars(ctx, width, height, unit, time, list, accent);
        break;
      case 'bokeh':
        drawBokeh(ctx, width, height, unit, time, list, accent);
        break;
      case 'confetti-rain':
        drawConfettiRain(ctx, width, height, unit, time, list, accent);
        break;
      case 'fireflies':
        drawFireflies(ctx, width, height, unit, time, list, accent);
        break;
      case 'snow':
        drawSnow(ctx, width, height, unit, time, list);
        break;
      case 'hearts':
        drawHearts(ctx, width, height, unit, time, list, accent);
        break;
      case 'bubbles':
        drawBubbles(ctx, width, height, unit, time, list, accent);
        break;
      case 'matrix':
        drawMatrix(ctx, width, height, unit, time, list, accent);
        break;
    }
  }
}
