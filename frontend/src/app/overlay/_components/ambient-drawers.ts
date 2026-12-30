import { FX_PALETTE, drawHeart, withAlpha } from './fx-utils';

export interface Seed {
  readonly u: number;
  readonly v: number;
  readonly a: number;
  readonly b: number;
  readonly c: number;
  readonly d: number;
  readonly e: number;
  readonly color: number;
}

export function drawSparkles(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const twinkle = (Math.sin(time * (1.4 + seed.a * 2) + seed.d * 6) + 1) / 2;
    if (twinkle < 0.12) continue;
    const x = seed.u * width + Math.sin(time * 0.6 + seed.b * 6) * unit * 1.6;
    const y = seed.v * height + Math.cos(time * 0.5 + seed.c * 6) * unit * 1.6;
    const radius = unit * (0.65 + twinkle * 1.5) * (0.8 + seed.e * 0.45);
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(time * 0.25 + seed.a * Math.PI);
    ctx.fillStyle = withAlpha(
      seed.color % 3 === 0 ? '#ffffff' : accent,
      0.25 + twinkle * 0.7,
    );
    ctx.beginPath();
    for (let point = 0; point < 8; point += 1) {
      const angle = (point * Math.PI) / 4;
      const reach = point % 2 === 0 ? radius * 1.7 : radius * 0.32;
      const px = Math.cos(angle) * reach;
      const py = Math.sin(angle) * reach;
      if (point === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }
}

export function drawStars(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const twinkle =
      0.32 +
      0.68 * ((Math.sin(time * (0.6 + seed.a * 1.4) + seed.d * 6) + 1) / 2);
    const x = seed.u * width + Math.sin(time * 0.18 + seed.b * 6) * unit * 0.6;
    const y = seed.v * height;
    const radius = unit * (0.22 + seed.c * 0.55);
    ctx.fillStyle = withAlpha(
      seed.color % 4 === 0 ? accent : '#ffffff',
      0.2 + twinkle * 0.65,
    );
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
    if (seed.e > 0.9) {
      ctx.strokeStyle = withAlpha('#ffffff', 0.2 + twinkle * 0.35);
      ctx.lineWidth = Math.max(0.6, unit * 0.12);
      ctx.beginPath();
      ctx.moveTo(x - radius * 3, y);
      ctx.lineTo(x + radius * 3, y);
      ctx.moveTo(x, y - radius * 3);
      ctx.lineTo(x, y + radius * 3);
      ctx.stroke();
    }
  }
}

export function drawBokeh(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const progress = (seed.v - time * (0.012 + seed.a * 0.02)) % 1;
    const normY = progress < 0 ? progress + 1 : progress;
    const x =
      (seed.u + Math.sin(time * (0.25 + seed.b * 0.4) + seed.c * 6) * 0.045) *
      width;
    const y = normY * height;
    const radius = unit * (2.6 + seed.d * 5.4);
    const color = seed.color % 3 === 0 ? '#ffffff' : accent;
    const gradient = ctx.createRadialGradient(x, y, 0, x, y, radius);
    gradient.addColorStop(0, withAlpha(color, 0.22));
    gradient.addColorStop(0.55, withAlpha(color, 0.09));
    gradient.addColorStop(1, withAlpha(color, 0));
    ctx.fillStyle = gradient;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  }
}

export function drawConfettiRain(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const yNorm = (seed.v + time * (0.055 + seed.b * 0.05)) % 1.06;
    const x =
      ((((seed.u + Math.sin(time * (0.8 + seed.a) + seed.c * 6) * 0.018) % 1) +
        1) %
        1) *
      width;
    const y = yNorm * height;
    const pieceWidth = unit * (0.75 + seed.d * 0.7);
    const pieceHeight = pieceWidth * 0.46;
    const color = seed.color === 0 ? accent : FX_PALETTE[seed.color]!;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(time * (1.4 + seed.e * 2.2) + seed.a * 6);
    ctx.fillStyle = withAlpha(color, 0.8);
    ctx.fillRect(-pieceWidth / 2, -pieceHeight / 2, pieceWidth, pieceHeight);
    ctx.restore();
  }
}

export function drawFireflies(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const x =
      (seed.u + Math.sin(time * (0.4 + seed.a * 0.5) + seed.b * 6) * 0.065) *
      width;
    const y =
      (seed.v + Math.cos(time * (0.35 + seed.c * 0.4) + seed.d * 6) * 0.05) *
      height;
    const pulse =
      0.3 +
      0.7 * ((Math.sin(time * (1.3 + seed.e * 1.5) + seed.a * 6) + 1) / 2);
    const radius = unit * (0.34 + seed.b * 0.42);
    const color = seed.color % 4 === 0 ? accent : '#ffd23f';
    ctx.fillStyle = withAlpha(color, 0.16 * pulse);
    ctx.beginPath();
    ctx.arc(x, y, radius * 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = withAlpha('#fff8c9', 0.85 * pulse);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  }
}

export function drawSnow(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
): void {
  for (const seed of seeds) {
    const yNorm = (seed.v + time * (0.032 + seed.b * 0.042)) % 1.05;
    const x =
      (seed.u + Math.sin(time * (0.4 + seed.a * 0.5) + seed.c * 6) * 0.025) *
      width;
    const y = yNorm * height;
    const radius = unit * (0.32 + seed.d * 0.6);
    ctx.fillStyle = withAlpha('#ffffff', 0.35 + seed.e * 0.45);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  }
}

export function drawHearts(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const progress = (seed.v - time * (0.035 + seed.b * 0.035)) % 1.08;
    const normY = progress < 0 ? progress + 1.08 : progress;
    const x =
      (seed.u + Math.sin(time * (0.6 + seed.a * 0.5) + seed.c * 6) * 0.035) *
      width;
    const y = normY * height;
    const size = unit * (1.0 + seed.d * 1.2);
    const alpha = 0.45 + 0.4 * ((Math.sin(time * 1.2 + seed.e * 6) + 1) / 2);
    const color = seed.color % 4 === 0 ? accent : '#ff4d7d';
    ctx.fillStyle = withAlpha(color, alpha);
    drawHeart(ctx, x, y, size);
  }
}

export function drawBubbles(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  for (const seed of seeds) {
    const progress = (seed.v - time * (0.02 + seed.a * 0.025)) % 1.06;
    const normY = progress < 0 ? progress + 1.06 : progress;
    const x =
      (seed.u + Math.sin(time * (0.5 + seed.b * 0.5) + seed.c * 6) * 0.025) *
      width;
    const y = normY * height;
    const radius = unit * (0.65 + seed.d * 1.15);
    const color = seed.color % 3 === 0 ? accent : '#7dd3fc';
    ctx.strokeStyle = withAlpha(color, 0.5);
    ctx.lineWidth = Math.max(0.8, unit * 0.16);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = withAlpha('#ffffff', 0.5);
    ctx.beginPath();
    ctx.arc(
      x - radius * 0.32,
      y - radius * 0.32,
      radius * 0.22,
      0,
      Math.PI * 2,
    );
    ctx.fill();
  }
}

export function drawMatrix(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  unit: number,
  time: number,
  seeds: readonly Seed[],
  accent: string,
): void {
  const glyph = unit * (0.45 + 0.25);
  for (const seed of seeds) {
    const x = seed.u * width;
    const speed = 0.1 + seed.a * 0.16;
    const head = ((seed.v + time * speed) % 1.18) - 0.12;
    const trail = 5 + Math.floor(seed.b * 6);
    for (let segment = 0; segment < trail; segment += 1) {
      const y = head * height - segment * glyph * 1.35;
      const alpha = (1 - segment / trail) * (0.25 + seed.d * 0.55);
      const color =
        segment === 0 ? '#ffffff' : seed.color % 3 === 0 ? accent : '#3ef2c8';
      ctx.fillStyle = withAlpha(color, alpha);
      ctx.fillRect(
        x + Math.sin(segment * 2.1 + seed.c * 6) * glyph * 0.35,
        y,
        glyph * (0.45 + seed.e * 0.35),
        glyph * 0.75,
      );
    }
  }
}
