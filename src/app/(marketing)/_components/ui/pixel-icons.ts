/**
 * Pixel-art icon registry. Every icon is a character map rendered as crisp SVG rects,
 * so it stays sharp at any size and matches the robot mascot's pixel language.
 */

export const ICON_PALETTE = {
  k: '#0b1324', // ink
  w: '#ffffff',
  e: '#e2e8f0',
  d: '#94a3b8',
  D: '#475569',
  E: '#3ef2c8', // robot eye mint
  m: '#3ef2c8',
  c: '#22d3ee',
  C: '#3b82f6',
  b: '#1d4ed8',
  r: '#ff4d7d',
  R: '#c9184a',
  p: '#ffa3bd',
  P: '#ff5c8a',
  g: '#22c55e',
  G: '#15803d',
  l: '#86efac',
  y: '#ffd23f',
  Y: '#f59e0b',
  o: '#fb923c',
  O: '#ea580c',
  t: '#b45309',
  T: '#78350f',
  v: '#a78bfa',
  V: '#7c3aed',
  s: '#7dd3fc', // sky
  h: '#34d399', // hill
} as const;

export type IconColor = keyof typeof ICON_PALETTE;

const ICON_MAPS = {
  logo: [
    '.kkkkkkkk.',
    '.kwwwwwwk.',
    '.kwwwwwwk.',
    '.kwkkkkwk.',
    '.kwkEkEwk.',
    '.kwkkkkwk.',
    '.kwwwwwwk.',
    '..kwwwwk..',
    '...kkkk...',
  ],
  rose: [
    '....kkkk....',
    '...krrrrk...',
    '..krpprrrk..',
    '..krpRrrrk..',
    '..krrrrRrk..',
    '...krrRRk...',
    '....kkkk....',
    '.....kgk....',
    '..kg.kgk....',
    '...kgkgk....',
    '....kgk.....',
    '.....kk.....',
  ],
  lollipop: [
    '...kkkkkk...',
    '..kppppppk..',
    '.kpppwwpppk.',
    '.kppwwwwppk.',
    '.kpwwppwwpk.',
    '.kpwpwwpwpk.',
    '.kpwwppwwpk.',
    '.kppwwwwppk.',
    '..kppppppk..',
    '...kkkkkk...',
    '.....kwk....',
    '.....kkk....',
  ],
  guitar: [
    '...kkkkkk...',
    '..kYYYYYYk..',
    '....kttk....',
    '....kttk....',
    '....kttk....',
    '....kttk....',
    '...kkttkk...',
    '..krrttrrk..',
    '.krwwttwwrk.',
    '.krwwttwwrk.',
    '.krrRttRrrk.',
    '..krrrrrrk..',
    '...kkkkkk...',
  ],
  rocket: [
    '.....kk.....',
    '....kwwk....',
    '....kwwk....',
    '...kkwwkk...',
    '..krrwwrrk..',
    '..krrwwrrk..',
    '..krRwwRrk..',
    '..krrwwrrk..',
    '.kRrrwwrrRk.',
    'kRRrrwwrrRRk',
    'kRkkrrrrkkRk',
    '.kkYYooYYkk.',
    '...kYooYk...',
    '....YooY....',
    '.....oo.....',
  ],
  crown: [
    '.kk..kk..kk.',
    'kYYkkYYkkYYk',
    'kYwYYwwYYwYk',
    'kYYRYYYYRYYk',
    '.kYYYmmYYYk.',
    '.kYYYYYYYYk.',
    '..kYYYYYYk..',
    '..kkkkkkkk..',
  ],
  coin: [
    '..kkkk..',
    '.kYYYYk.',
    'kYYyyYYk',
    'kYywwyYk',
    'kYywwyYk',
    'kYYyyYYk',
    '.kYYYYk.',
    '..kkkk..',
  ],
  heart: [
    '.kk...kk.',
    'krrk.krrk',
    'krprkrrrk',
    'krpprrrrk',
    '.krrrrrk.',
    '..krrrk..',
    '...krk...',
    '....k....',
  ],
  check: [
    '........kk',
    '.......kmm',
    '......kmmk',
    'kk...kmmk.',
    'kmk.kmmk..',
    '.kmmmmmk..',
    '..kmmmk...',
    '...kkk....',
  ],
  arrow: [
    '.......kk.',
    '......kmmk',
    '.....kmmmk',
    'kkkkkkmmmk',
    'kmmmmmmmmk',
    'kkkkkkmmmk',
    '.....kmmmk',
    '......kmmk',
  ],
  spark: [
    '...k...',
    '..kmk..',
    '.kmmmk.',
    'kmmwmmk',
    '.kmmmk.',
    '..kmk..',
    '...k...',
  ],
  plus: [
    '...kkk...',
    '...kmk...',
    '...kmk...',
    'kkkkmkkkk',
    'kmmmmmmmk',
    'kkkkmkkkk',
    '...kmk...',
    '...kmk...',
    '...kkk...',
  ],
  menu: [
    'kkkkkkkkkkkk',
    'kkkkkkkkkkkk',
    '............',
    'kkkkkkkkkkkk',
    'kkkkkkkkkkkk',
    '............',
    'kkkkkkkkkkkk',
    'kkkkkkkkkkkk',
  ],
  close: [
    'kk......kk',
    'kkk....kkk',
    '.kkk..kkk.',
    '..kkkkkk..',
    '...kkkk...',
    '...kkkk...',
    '..kkkkkk..',
    '.kkk..kkk.',
    'kkk....kkk',
    'kk......kk',
  ],
  play: [
    'kk......',
    'kkkk....',
    'kkkkkk..',
    'kkkkkkkk',
    'kkkkkkkk',
    'kkkkkk..',
    'kkkk....',
    'kk......',
  ],
  image: [
    'kkkkkkkkkkkkkk',
    'kwwwwwwwwwwwwk',
    'kwsssssssssswk',
    'kwssssssyysswk',
    'kwssssssyysswk',
    'kwsssssssssswk',
    'kwsssshhsssswk',
    'kwssshhhhssswk',
    'kwsshhhhhhsswk',
    'kwshhhhhhhhswk',
    'kwhhhhhhhhhhwk',
    'kwwwwwwwwwwwwk',
    'kkkkkkkkkkkkkk',
  ],
  cube: [
    '.....kkkk.....',
    '...kkcccckk...',
    '.kkcccccccckk.',
    'kcccccccccccck',
    'kcccccccccccck',
    'kkkkkkkkkkkkkk',
    'kwwwwwwwwwwwwk',
    'kwwwwwwwwwwwwk',
    'kwwwkkkkkkwwwk',
    'kwwwkmmmmkwwwk',
    'kwwwkmmmmkwwwk',
    'kwwwkkkkkkwwwk',
    'kwwwwwwwwwwwwk',
    'kkkkkkkkkkkkkk',
  ],
} as const satisfies Record<string, readonly string[]>;

export type IconName = keyof typeof ICON_MAPS;

export type PixelPath = { readonly d: string; readonly fill: string };

type PixelRun = {
  x: number;
  y: number;
  width: number;
  height: number;
  fill: string;
};

function buildPaths(
  rows: readonly string[],
  colors: Record<string, string>,
): PixelPath[] {
  // Merge horizontal runs per row, then stack identical runs vertically.
  const runs: PixelRun[] = [];
  const open = new Map<string, PixelRun>();

  rows.forEach((row, y) => {
    const seen = new Set<string>();
    let x = 0;
    while (x < row.length) {
      const ch = row[x];
      if (!ch || ch === '.' || ch === ' ') {
        x += 1;
        continue;
      }
      let end = x + 1;
      while (end < row.length && row[end] === ch) end += 1;
      const fill = colors[ch];
      if (fill) {
        const width = end - x;
        const key = `${fill}|${x}|${width}`;
        const prev = open.get(key);
        if (prev && prev.y + prev.height === y) {
          prev.height += 1;
        } else {
          const run: PixelRun = { x, y, width, height: 1, fill };
          runs.push(run);
          open.set(key, run);
        }
        seen.add(key);
      }
      x = end;
    }
    for (const key of open.keys()) {
      if (!seen.has(key)) open.delete(key);
    }
  });

  const segments = new Map<string, string[]>();
  for (const run of runs) {
    const list = segments.get(run.fill) ?? [];
    list.push(`M${run.x} ${run.y}h${run.width}v${run.height}h-${run.width}z`);
    segments.set(run.fill, list);
  }

  return Array.from(segments, ([fill, parts]) => ({
    fill,
    d: parts.join(''),
  }));
}

export const ICON_DEFAULTS: Record<
  IconName,
  { width: number; height: number; rows: readonly string[] }
> = (() => {
  const out = {} as Record<
    IconName,
    { width: number; height: number; rows: readonly string[] }
  >;
  (Object.keys(ICON_MAPS) as IconName[]).forEach((name) => {
    const rows = ICON_MAPS[name];
    out[name] = { width: rows[0].length, height: rows.length, rows };
  });
  return out;
})();

const DEFAULT_PATHS: Record<IconName, PixelPath[]> = (() => {
  const out = {} as Record<IconName, PixelPath[]>;
  (Object.keys(ICON_DEFAULTS) as IconName[]).forEach((name) => {
    out[name] = buildPaths(ICON_DEFAULTS[name].rows, ICON_PALETTE);
  });
  return out;
})();

export function getIconPaths(
  name: IconName,
  palette?: Partial<Record<string, string>>,
): PixelPath[] {
  if (!palette) return DEFAULT_PATHS[name];
  return buildPaths(ICON_DEFAULTS[name].rows, { ...ICON_PALETTE, ...palette });
}
