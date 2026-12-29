/**
 * Deterministic particle configs for the live-demo stream effects.
 * Everything is computed once at module load from seeded PRNGs so server and
 * client renders (and repeat visits) stay identical.
 */

export interface BurstParticle {
  readonly x: number;
  readonly y: number;
  readonly dx: number;
  readonly dy: number;
  readonly rot: number;
  readonly size: number;
  readonly delay: number;
  readonly dur: number;
  readonly color: string;
}

export interface CoinParticle {
  readonly x: number;
  readonly size: number;
  readonly delay: number;
  readonly dur: number;
  readonly color: string;
}

export interface HeartParticle {
  readonly x: number;
  readonly bottom: number;
  readonly dx: number;
  readonly dur: number;
  readonly delay: number;
  readonly size: number;
  readonly palette: { readonly r: string; readonly p: string };
}

function mulberry32(seed: number): () => number {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface BurstOptions {
  readonly spreadX: number;
  readonly spreadY: number;
  readonly baseY: number;
  readonly dx: number;
  readonly dyMin: number;
  readonly dyMax: number;
  readonly sizeMin: number;
  readonly sizeMax: number;
  readonly durMin: number;
  readonly durMax: number;
}

function makeBurst(
  seed: number,
  count: number,
  colors: readonly string[],
  opts: BurstOptions,
): readonly BurstParticle[] {
  const rand = mulberry32(seed);
  return Array.from({ length: count }, (_, index) => ({
    x: Math.round(50 + (rand() - 0.5) * opts.spreadX),
    y: Math.round(opts.baseY + (rand() - 0.5) * opts.spreadY),
    dx: Math.round((rand() - 0.5) * 2 * opts.dx),
    dy: Math.round(opts.dyMin + rand() * (opts.dyMax - opts.dyMin)),
    rot: Math.round((rand() - 0.5) * 520),
    size: Math.round(opts.sizeMin + rand() * (opts.sizeMax - opts.sizeMin)),
    delay: Math.round(rand() * 170),
    dur: Math.round(opts.durMin + rand() * (opts.durMax - opts.durMin)),
    color: colors[index % colors.length] ?? '#ffffff',
  }));
}

export const CONFETTI: readonly BurstParticle[] = makeBurst(
  11,
  20,
  ['#3ef2c8', '#22d3ee', '#3b82f6', '#ffd23f', '#ff5c8a', '#a78bfa', '#ffffff'],
  {
    spreadX: 18,
    spreadY: 10,
    baseY: 50,
    dx: 140,
    dyMin: -130,
    dyMax: 110,
    sizeMin: 6,
    sizeMax: 11,
    durMin: 900,
    durMax: 1400,
  },
);

export const EXHAUST: readonly BurstParticle[] = makeBurst(
  23,
  16,
  ['#ffd23f', '#fb923c', '#f59e0b', '#ffffff'],
  {
    spreadX: 14,
    spreadY: 8,
    baseY: 62,
    dx: 44,
    dyMin: 70,
    dyMax: 190,
    sizeMin: 5,
    sizeMax: 10,
    durMin: 520,
    durMax: 860,
  },
);

const COIN_COLORS = ['#ffd23f', '#f59e0b', '#ffe066', '#ffd23f'];

export const COINS: readonly CoinParticle[] = (() => {
  const rand = mulberry32(41);
  return Array.from({ length: 16 }, (_, index) => ({
    x: Math.round(4 + rand() * 92),
    size: Math.round(8 + rand() * 5),
    delay: Math.round(rand() * 650),
    dur: Math.round(950 + rand() * 550),
    color: COIN_COLORS[index % COIN_COLORS.length] ?? '#ffd23f',
  }));
})();

const HEART_PALETTES = [
  { r: '#ff5c8a', p: '#ffb3c7' },
  { r: '#ff4d7d', p: '#ffd0dc' },
  { r: '#a78bfa', p: '#ddd6fe' },
  { r: '#22d3ee', p: '#cffafe' },
] as const;

export const HEARTS: readonly HeartParticle[] = (() => {
  const rand = mulberry32(59);
  return Array.from({ length: 8 }, (_, index) => ({
    x: Math.round(16 + rand() * 68),
    bottom: Math.round(24 + rand() * 30),
    dx: Math.round((rand() - 0.5) * 70),
    dur: Math.round(1300 + rand() * 650),
    delay: Math.round(rand() * 420),
    size: Math.round(13 + rand() * 7),
    palette: HEART_PALETTES[index % HEART_PALETTES.length] ?? HEART_PALETTES[0],
  }));
})();

export const EQ_BARS: readonly number[] = [28, 50, 74, 42, 82, 58, 38, 70, 32];
