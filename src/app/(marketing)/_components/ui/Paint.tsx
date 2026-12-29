'use client';

import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type ElementType,
  type ReactNode,
} from 'react';
import './paint.css';

type Tone = 'light' | 'dark';

type PaintProps = {
  id?: string;
  children: ReactNode;
  className?: string;
  /** Tile palette: "light" for white/light sections, "dark" for ink sections. */
  tone?: Tone;
  /** Extra delay (ms) added before the wiping wave starts. */
  delay?: number;
  /** Wrapper element, e.g. "h2", "p" or "article". */
  as?: ElementType;
  maxTiles?: number;
  /** Time (ms) the erasing wave takes to sweep across the block. */
  spread?: number;
};

type Tile = { color: string; flash: string; delay: number };

type PaintState = {
  armed: boolean;
  painted: boolean;
  animating: boolean;
  cols: number;
  rows: number;
  tiles: Tile[];
};

const LIGHT_TILES = ['#ffffff', '#f5f8fc', '#eef3f9', '#ffffff'];
const DARK_TILES = ['#0b1426', '#0e1930', '#0a1222', '#101c36'];
const LIGHT_FLASH = ['#10b981', '#06b6d4', '#3b82f6', '#3ef2c8', '#34d399'];
const DARK_FLASH = ['#3ef2c8', '#22d3ee', '#60a5fa', '#3b82f6', '#a78bfa'];

/** Tiles only exist in the DOM near the viewport; far blocks stay light. */
const NEAR_MARGIN = '700px 0px 700px 0px';

/** Deterministic hash → 0..1 so tiles never flicker between renders. */
function hash(n: number) {
  let x = Math.imul(n ^ 0x9e3779b1, 0x85ebca6b);
  x ^= x >>> 13;
  x = Math.imul(x, 0xc2b2ae35);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967295;
}

function computeGrid(width: number, height: number, maxTiles: number) {
  const target = width < 520 ? 26 : 40;
  let cols = Math.max(4, Math.min(14, Math.round(width / target)));
  let rows = Math.max(2, Math.min(14, Math.round(height / target)));
  while (cols * rows > maxTiles) {
    if (cols >= rows && cols > 4) cols -= 1;
    else if (rows > 2) rows -= 1;
    else break;
  }
  return { cols, rows };
}

function buildTiles(
  cols: number,
  rows: number,
  tone: Tone,
  delay: number,
  spread: number,
): Tile[] {
  const tilePalette = tone === 'dark' ? DARK_TILES : LIGHT_TILES;
  const flashes = tone === 'dark' ? DARK_FLASH : LIGHT_FLASH;
  const seed = cols * 131 + rows * 17 + 7;
  const tiles: Tile[] = [];

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const i = r * cols + c;
      const h1 = hash(seed + i * 13 + 1);
      const h2 = hash(seed + i * 29 + 5);
      const h3 = hash(seed + i * 53 + 9);
      // The wave sweeps mostly left → right, with a bit of top → bottom and jitter.
      const wave =
        (c / Math.max(1, cols - 1)) * 0.76 + (r / Math.max(1, rows - 1)) * 0.24;
      const order = Math.min(1.15, Math.max(0, wave + (h1 - 0.5) * 0.28));
      tiles.push({
        color:
          tilePalette[Math.floor(h3 * tilePalette.length)] ??
          tilePalette[0] ??
          '#ffffff',
        flash:
          h2 < 0.1
            ? '#ffd23f'
            : (flashes[Math.floor(h3 * flashes.length)] ??
              flashes[0] ??
              '#3ef2c8'),
        delay: Math.round(delay + order * spread),
      });
    }
  }
  return tiles;
}

/**
 * Wraps a block of content in a "blank canvas" grid of pixel tiles.
 * When the block scrolls into view, tiles pop in accent colours and vanish in a
 * left-to-right wave — as if the little robot were painting the page as you scroll.
 * Scrolling the block fully out of view re-arms it so the repaint happens again.
 * Tiles are only mounted while the block is near the viewport to keep the DOM
 * light on a page with dozens of painted blocks.
 */
export function Paint({
  id,
  children,
  className = '',
  tone = 'light',
  delay = 0,
  as = 'div',
  maxTiles = 120,
  spread = 520,
}: PaintProps) {
  const ref = useRef<HTMLElement | null>(null);
  const finishTimer = useRef<number | null>(null);
  const [state, setState] = useState<PaintState>({
    armed: false,
    painted: true,
    animating: false,
    cols: 0,
    rows: 0,
    tiles: [],
  });

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    let disposed = false;
    let resizeRaf = 0;
    let cols = 4;
    let rows = 2;
    let armed = false;
    let painted = true;
    let near = false;

    const measure = () => {
      const rect = el.getBoundingClientRect();
      if (rect.width < 4 || rect.height < 4) return null;
      return { rect, ...computeGrid(rect.width, rect.height, maxTiles) };
    };

    // Determine initial arm state without touching the DOM yet. Blocks below
    // the fold start covered as soon as they approach the viewport.
    const first = measure();
    if (!first) return;
    cols = first.cols;
    rows = first.rows;
    const vh = window.innerHeight || 800;
    armed = first.rect.top > vh * 0.82 || first.rect.bottom <= 0;
    painted = !armed;

    const clearFinishTimer = () => {
      if (finishTimer.current !== null) {
        window.clearTimeout(finishTimer.current);
        finishTimer.current = null;
      }
    };

    const ensureTiles = () => {
      const next = measure();
      if (!next) return;
      cols = next.cols;
      rows = next.rows;
      setState((prev) => ({
        ...prev,
        armed,
        painted,
        cols,
        rows,
        tiles: buildTiles(cols, rows, tone, delay, spread),
      }));
    };

    const paint = () => {
      if (painted) return;
      if (!near) {
        near = true;
        ensureTiles();
      }
      painted = true;
      setState((prev) => ({
        ...prev,
        armed: true,
        painted: true,
        animating: true,
      }));
      window.dispatchEvent(
        new CustomEvent('donaraid:paint', { detail: { tone } }),
      );
      clearFinishTimer();
      finishTimer.current = window.setTimeout(
        () => {
          finishTimer.current = null;
          setState((prev) =>
            prev.animating ? { ...prev, animating: false } : prev,
          );
        },
        delay + spread * 1.2 + 480,
      );
    };

    const unpaint = () => {
      if (!painted && armed) return;
      clearFinishTimer();
      painted = false;
      armed = true;
      setState((prev) =>
        prev.armed && !prev.painted && !prev.animating
          ? prev
          : { ...prev, armed: true, painted: false, animating: false },
      );
    };

    // Near observer: mount tiles shortly before a block enters the viewport
    // and remove them again once it is far away.
    const nearObserver = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            near = true;
            ensureTiles();
          } else {
            near = false;
            setState((prev) =>
              prev.tiles.length ? { ...prev, tiles: [] } : prev,
            );
          }
        }
      },
      { rootMargin: NEAR_MARGIN },
    );
    nearObserver.observe(el);

    // Paint observer: reveal when the block is visibly entering the viewport,
    // re-arm it after it scrolls out.
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            if (entry.intersectionRatio >= 0.1) paint();
          } else {
            unpaint();
          }
        }
      },
      { threshold: [0, 0.1], rootMargin: '0px 0px -8% 0px' },
    );
    observer.observe(el);

    const resizeObserver = new ResizeObserver(() => {
      if (resizeRaf) return;
      resizeRaf = requestAnimationFrame(() => {
        resizeRaf = 0;
        if (disposed) return;
        const next = measure();
        if (!next) return;
        if (next.cols === cols && next.rows === rows) return;
        cols = next.cols;
        rows = next.rows;
        if (near) {
          const tiles = buildTiles(cols, rows, tone, delay, spread);
          setState((prev) => ({ ...prev, cols, rows, tiles }));
        }
      });
    });
    resizeObserver.observe(el);

    return () => {
      disposed = true;
      if (resizeRaf) cancelAnimationFrame(resizeRaf);
      clearFinishTimer();
      nearObserver.disconnect();
      observer.disconnect();
      resizeObserver.disconnect();
    };
  }, [tone, delay, maxTiles, spread]);

  const Tag: ElementType = as;

  return (
    <Tag
      ref={ref}
      id={id}
      className={`paint ${className}`.trim()}
      data-armed={state.armed ? 'true' : 'false'}
      data-painted={state.painted ? 'true' : 'false'}
      data-animating={state.animating ? 'true' : 'false'}
    >
      {children}
      {state.tiles.length > 0 ? (
        <span
          className="paint-tiles"
          aria-hidden="true"
          style={{
            gridTemplateColumns: `repeat(${state.cols}, 1fr)`,
            gridTemplateRows: `repeat(${state.rows}, 1fr)`,
          }}
        >
          {state.tiles.map((tile, index) => (
            <span
              key={index}
              className="paint-tile"
              style={
                {
                  '--tile-color': tile.color,
                  '--tile-flash': tile.flash,
                  '--tile-delay': `${tile.delay}ms`,
                } as CSSProperties
              }
            />
          ))}
        </span>
      ) : null}
    </Tag>
  );
}
