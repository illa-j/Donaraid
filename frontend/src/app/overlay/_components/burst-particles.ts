import { FX_PALETTE, drawHeart, randomBetween, withAlpha } from './fx-utils';

export type BurstKind = 'confetti' | 'hearts' | 'sparks';

export interface BurstParticle {
  readonly x: number;
  readonly y: number;
  readonly vx: number;
  readonly vy: number;
  readonly size: number;
  readonly rot: number;
  readonly vr: number;
  readonly phase: number;
  readonly color: string;
}

export const BURST_DURATION: Record<BurstKind, number> = {
  confetti: 2.5,
  hearts: 2.4,
  sparks: 1.5,
};

export function createParticles(
  kind: BurstKind,
  accent: string,
  factor: number,
  sceneWidth: number,
  sceneHeight: number,
): BurstParticle[] {
  const palette = [accent, ...FX_PALETTE];
  if (kind === 'confetti') {
    const count = Math.round(78 * factor);
    return Array.from({ length: count }, (_, index) => ({
      x: sceneWidth * 0.5 + randomBetween(-2, 2),
      y: sceneHeight * 0.38 + randomBetween(-2, 2),
      vx: randomBetween(-72, 72),
      vy: randomBetween(-105, -22),
      size: randomBetween(1.2, 2.5),
      rot: randomBetween(0, Math.PI * 2),
      vr: randomBetween(-9, 9),
      phase: randomBetween(0, Math.PI * 2),
      color: palette[index % palette.length]!,
    }));
  }
  if (kind === 'sparks') {
    const count = Math.round(58 * factor);
    return Array.from({ length: count }, (_, index) => {
      const angle = randomBetween(0, Math.PI * 2);
      const speed = randomBetween(32, 128) * (0.8 + factor * 0.25);
      return {
        x: sceneWidth * 0.5,
        y: sceneHeight * 0.4,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        size: randomBetween(0.9, 2.1),
        rot: 0,
        vr: 0,
        phase: randomBetween(0, Math.PI * 2),
        color:
          index % 3 === 0
            ? '#ffffff'
            : index % 3 === 1
              ? palette[0]!
              : '#ffd23f',
      };
    });
  }
  const count = Math.round(26 * factor);
  return Array.from({ length: count }, (_, index) => ({
    x: randomBetween(sceneWidth * 0.08, sceneWidth * 0.92),
    y: sceneHeight + randomBetween(2, 14),
    vx: 0,
    vy: -randomBetween(20, 42),
    size: randomBetween(1.3, 2.6),
    rot: 0,
    vr: 0,
    phase: randomBetween(0, Math.PI * 2),
    color: index % 4 === 0 ? accent : '#ff4d7d',
  }));
}

export function drawParticles(
  ctx: CanvasRenderingContext2D,
  kind: BurstKind,
  particles: readonly BurstParticle[],
  elapsed: number,
  unit: number,
): void {
  const duration = BURST_DURATION[kind];
  const fadeStart = kind === 'sparks' ? duration * 0.35 : duration * 0.62;
  for (const particle of particles) {
    const alpha = Math.max(
      0,
      Math.min(
        1,
        1 - Math.max(0, elapsed - fadeStart) / (duration - fadeStart),
      ),
    );
    if (alpha <= 0) continue;

    if (kind === 'confetti') {
      const x = (particle.x + particle.vx * elapsed) * unit;
      const y =
        (particle.y + particle.vy * elapsed + 0.5 * 92 * elapsed * elapsed) *
        unit;
      const width = particle.size * unit;
      const height = width * 0.52;
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(particle.rot + particle.vr * elapsed);
      ctx.fillStyle = withAlpha(particle.color, alpha);
      ctx.fillRect(-width / 2, -height / 2, width, height);
      ctx.restore();
    } else if (kind === 'sparks') {
      const damping = (1 - Math.exp(-2.6 * elapsed)) / 2.6;
      const currentVx = particle.vx * Math.exp(-2.6 * elapsed);
      const currentVy = particle.vy * Math.exp(-2.6 * elapsed) + 22 * elapsed;
      const x = (particle.x + particle.vx * damping) * unit;
      const y =
        (particle.y + particle.vy * damping + 11 * elapsed * elapsed) * unit;
      const tailX = x - currentVx * unit * 0.035;
      const tailY = y - currentVy * unit * 0.035;
      ctx.strokeStyle = withAlpha(particle.color, alpha);
      ctx.lineWidth = Math.max(0.8, particle.size * unit * 0.3);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(tailX, tailY);
      ctx.lineTo(x, y);
      ctx.stroke();
      ctx.fillStyle = withAlpha('#ffffff', alpha * 0.9);
      ctx.beginPath();
      ctx.arc(x, y, Math.max(0.6, particle.size * unit * 0.22), 0, Math.PI * 2);
      ctx.fill();
    } else {
      const x =
        (particle.x + Math.sin(elapsed * 2.4 + particle.phase) * 2.3) * unit;
      const y = (particle.y + particle.vy * elapsed) * unit;
      const size =
        particle.size *
        unit *
        (1 + Math.sin(elapsed * 3 + particle.phase) * 0.08);
      ctx.fillStyle = withAlpha(particle.color, alpha * 0.9);
      drawHeart(ctx, x, y, size * 1.6);
    }
  }
}
