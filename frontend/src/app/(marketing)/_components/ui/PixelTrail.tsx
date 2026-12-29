'use client';

import { useEffect, useRef } from 'react';

type Rgb = [number, number, number];

type Particle = {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  life: number;
  maxLife: number;
  gravity: number;
  color: Rgb;
};

const COLOR_STOPS: Array<{ at: number; rgb: Rgb }> = [
  { at: 0, rgb: [5, 150, 105] }, // emerald-600
  { at: 0.5, rgb: [8, 145, 178] }, // cyan-600
  { at: 1, rgb: [29, 78, 216] }, // blue-700
];

function colorAt(t: number): Rgb {
  const clamped = Math.min(1, Math.max(0, t));
  let from = COLOR_STOPS[0]!;
  for (let i = 1; i < COLOR_STOPS.length; i++) {
    const to = COLOR_STOPS[i]!;
    if (clamped <= to.at) {
      const f = (clamped - from.at) / (to.at - from.at);
      return [
        Math.round(from.rgb[0] + (to.rgb[0] - from.rgb[0]) * f),
        Math.round(from.rgb[1] + (to.rgb[1] - from.rgb[1]) * f),
        Math.round(from.rgb[2] + (to.rgb[2] - from.rgb[2]) * f),
      ];
    }
    from = to;
  }
  return COLOR_STOPS[COLOR_STOPS.length - 1]!.rgb;
}

const MAX_PARTICLES = 600;

export function PixelTrail() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    // Touch pointers would draw the trail while scrolling; keep it desktop-only.
    if (!window.matchMedia('(pointer: fine)').matches) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let rafId = 0;
    let lastTime = 0;
    let lastX = 0;
    let lastY = 0;
    let hasLast = false;
    const particles: Particle[] = [];

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const step = (now: number) => {
      const delta = Math.min(now - lastTime, 48);
      lastTime = now;
      const k = delta / 16.667;
      ctx.clearRect(0, 0, width, height);

      for (let i = particles.length - 1; i >= 0; i--) {
        const p = particles[i];
        if (!p) continue;
        p.life -= delta;
        if (p.life <= 0) {
          particles.splice(i, 1);
          continue;
        }
        p.vy += p.gravity * k;
        p.x += p.vx * k;
        p.y += p.vy * k;

        const t = p.life / p.maxLife;
        const size = Math.max(1, Math.round(p.size * (0.45 + 0.55 * t)));
        ctx.globalAlpha = Math.min(1, t * 1.5);
        ctx.fillStyle = `rgb(${p.color[0]}, ${p.color[1]}, ${p.color[2]})`;
        ctx.fillRect(
          Math.round(p.x - size / 2),
          Math.round(p.y - size / 2),
          size,
          size,
        );
      }
      ctx.globalAlpha = 1;

      if (particles.length > 0) {
        rafId = requestAnimationFrame(step);
      } else {
        rafId = 0;
        ctx.clearRect(0, 0, width, height);
      }
    };

    const ensureLoop = () => {
      if (!rafId) {
        lastTime = performance.now();
        rafId = requestAnimationFrame(step);
      }
    };

    const trimParticles = () => {
      if (particles.length > MAX_PARTICLES) {
        particles.splice(0, particles.length - MAX_PARTICLES);
      }
    };

    const onPointerMove = (event: PointerEvent) => {
      const x = event.clientX;
      const y = event.clientY;
      if (!hasLast) {
        lastX = x;
        lastY = y;
        hasLast = true;
        return;
      }

      const dx = x - lastX;
      const dy = y - lastY;
      const dist = Math.hypot(dx, dy);
      const spacing = 12;
      if (dist < spacing) return;

      const steps = Math.min(Math.floor(dist / spacing), 12);
      const ux = dx / dist;
      const uy = dy / dist;

      for (let i = 1; i <= steps; i++) {
        const px = lastX + ux * spacing * i;
        const py = lastY + uy * spacing * i;
        const life = 520 + Math.random() * 260;
        particles.push({
          x: px + (Math.random() - 0.5) * 8,
          y: py + (Math.random() - 0.5) * 8,
          vx: (Math.random() - 0.5) * 0.5 - ux * 0.35,
          vy: (Math.random() - 0.5) * 0.5 - uy * 0.35 + 0.12,
          size: 4 + Math.random() * 4.5,
          life,
          maxLife: life,
          gravity: 0,
          color: colorAt(
            px / Math.max(width, 1) + (Math.random() - 0.5) * 0.08,
          ),
        });
      }
      trimParticles();
      lastX += ux * spacing * steps;
      lastY += uy * spacing * steps;
      ensureLoop();
    };

    const onPointerDown = (event: PointerEvent) => {
      const { clientX: x, clientY: y } = event;
      for (let i = 0; i < 24; i++) {
        const angle = Math.random() * Math.PI * 2;
        const speed = 1.1 + Math.random() * 3.6;
        const life = 550 + Math.random() * 450;
        particles.push({
          x,
          y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - 0.6,
          size: 4 + Math.random() * 5,
          life,
          maxLife: life,
          gravity: 0.09,
          color: colorAt(
            Math.min(
              1,
              Math.max(0, x / Math.max(width, 1) + (Math.random() - 0.5) * 0.3),
            ),
          ),
        });
      }
      trimParticles();
      ensureLoop();
    };

    const onPointerLeave = () => {
      hasLast = false;
    };

    window.addEventListener('pointermove', onPointerMove, { passive: true });
    window.addEventListener('pointerdown', onPointerDown, { passive: true });
    window.addEventListener('resize', resize);
    document.addEventListener('pointerleave', onPointerLeave);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('resize', resize);
      document.removeEventListener('pointerleave', onPointerLeave);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="pointer-events-none fixed inset-0 z-30 h-full w-full"
      aria-hidden="true"
    />
  );
}
