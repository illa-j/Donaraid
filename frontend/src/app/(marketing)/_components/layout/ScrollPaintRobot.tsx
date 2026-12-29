'use client';

import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { PRIMARY_NAVIGATION } from '../data/navigation';
import { usePrefersReducedMotion } from '../hooks/useMediaQuery';
import { BoltFallback } from '../three/BoltFallback';
import { BoltFigure } from '../three/BoltFigure';
import './scroll-paint-robot.css';

const ROBOT_HEIGHT = 52;
const DEFAULT_SECTION_ID = PRIMARY_NAVIGATION[0]?.id ?? 'demo';
const SPARK_COLORS = [
  '#3ef2c8',
  '#22d3ee',
  '#3b82f6',
  '#ffd23f',
  '#34d399',
  '#a78bfa',
];

/**
 * Fixed "paint rail" on the left (desktop only). Bolt rides the rail with
 * scroll progress; every time a <Paint> block repaints on screen it hops,
 * flashes a PAINT! tag and sprays pixel sparks.
 */
export function ScrollPaintRobot() {
  const railRef = useRef<HTMLDivElement | null>(null);
  const robotRef = useRef<HTMLDivElement | null>(null);
  const fillRef = useRef<HTMLSpanElement | null>(null);
  const paintTimer = useRef<number | null>(null);
  const activeRef = useRef<string>(DEFAULT_SECTION_ID);
  const boltMountedRef = useRef(false);

  const reducedMotion = usePrefersReducedMotion();
  const [active, setActive] = useState<string>(DEFAULT_SECTION_ID);
  const [painting, setPainting] = useState(false);
  const [visible, setVisible] = useState(false);
  const [boltMounted, setBoltMounted] = useState(false);

  useEffect(() => {
    const rail = railRef.current;
    const robot = robotRef.current;
    if (!rail || !robot) return;

    const reduced = window.matchMedia(
      '(prefers-reduced-motion: reduce)',
    ).matches;
    let railHeight = rail.clientHeight;
    let target = 0;
    let current = 0;
    let raf = 0;

    const render = () => {
      robot.style.transform = `translate3d(0, ${current}px, 0)`;
      if (fillRef.current) {
        fillRef.current.style.height = `${Math.round(current + ROBOT_HEIGHT / 2)}px`;
      }
    };

    const tick = () => {
      raf = 0;
      if (reduced) {
        current = target;
        render();
        return;
      }
      current += (target - current) * 0.22;
      if (Math.abs(target - current) < 0.4) {
        current = target;
        render();
        return;
      }
      render();
      raf = requestAnimationFrame(tick);
    };

    const update = () => {
      const doc = document.documentElement;
      const maxScroll = Math.max(1, doc.scrollHeight - window.innerHeight);
      const progress = Math.min(1, Math.max(0, window.scrollY / maxScroll));
      target = progress * Math.max(0, railHeight - ROBOT_HEIGHT);
      if (!raf) raf = requestAnimationFrame(tick);

      const marker = window.innerHeight * 0.45;
      let currentActive: string = DEFAULT_SECTION_ID;
      for (const section of PRIMARY_NAVIGATION) {
        const el = document.getElementById(section.id);
        if (el && el.getBoundingClientRect().top <= marker) {
          currentActive = section.id;
        }
      }
      if (activeRef.current !== currentActive) {
        activeRef.current = currentActive;
        setActive(currentActive);
      }

      // Stay out of the hero's way; slide in once the page starts scrolling.
      const shouldShow = window.scrollY > 120;
      setVisible((prev) => (prev === shouldShow ? prev : shouldShow));

      // Boot the mini 3D Bolt only after the rail first appears; keep it
      // mounted afterwards so scrolling back up doesn't reload the model.
      if (shouldShow && !boltMountedRef.current) {
        boltMountedRef.current = true;
        setBoltMounted(true);
      }
    };

    const onResize = () => {
      railHeight = rail.clientHeight;
      update();
    };

    update();
    render();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', onResize);
    return () => {
      if (raf) cancelAnimationFrame(raf);
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', onResize);
    };
  }, []);

  // React to paint events dispatched by <Paint /> blocks.
  useEffect(() => {
    const onPaint = () => {
      setPainting(true);
      if (paintTimer.current) window.clearTimeout(paintTimer.current);
      paintTimer.current = window.setTimeout(() => {
        paintTimer.current = null;
        setPainting(false);
      }, 760);
    };
    window.addEventListener('donaraid:paint', onPaint);
    return () => {
      window.removeEventListener('donaraid:paint', onPaint);
      if (paintTimer.current) window.clearTimeout(paintTimer.current);
    };
  }, []);

  return (
    <aside
      className={`paint-rail on-dark pointer-events-none fixed top-1/2 left-4 z-40 hidden h-[54vh] w-[60px] xl:block ${
        visible ? 'is-visible' : ''
      }`}
      aria-label="Scroll progress"
      aria-hidden={!visible}
      inert={!visible}
    >
      <div
        ref={railRef}
        className="paint-rail__card pointer-events-auto relative h-full w-full border-2 border-ink bg-white/90 shadow-[3px_3px_0_rgba(11,19,36,0.22)] backdrop-blur-sm"
      >
        <span className="paint-rail__track" aria-hidden="true" />
        <span ref={fillRef} className="paint-rail__fill" aria-hidden="true" />

        <nav aria-label="Page sections" className="absolute inset-0">
          {PRIMARY_NAVIGATION.map((section, index) => (
            <a
              key={section.id}
              href={section.href}
              className={`rail-node group ${active === section.id ? 'is-active' : ''}`}
              style={{
                top: `${((index + 1) / (PRIMARY_NAVIGATION.length + 1)) * 100}%`,
              }}
              aria-label={section.label}
              aria-current={active === section.id ? 'location' : undefined}
            >
              <span className="rail-node__box" aria-hidden="true" />
              <span className="rail-node__label" aria-hidden="true">
                {section.label}
              </span>
            </a>
          ))}
        </nav>

        <div
          ref={robotRef}
          className={`rail-robot ${painting ? 'is-painting' : ''}`}
          aria-hidden="true"
        >
          <span className="rail-robot__tag">PAINT!</span>
          <span className="rail-robot__sparks">
            {SPARK_COLORS.map((color, index) => (
              <span
                key={color}
                style={
                  {
                    '--spark-color': color,
                    '--spark-i': index,
                  } as CSSProperties
                }
              />
            ))}
          </span>
          <div className="rail-robot__bob">
            {boltMounted ? (
              reducedMotion ? (
                <BoltFallback className="h-full w-full object-contain" />
              ) : (
                <BoltFigure
                  variant="compact"
                  greet={false}
                  tilt={false}
                  decorative
                  className="h-full w-full"
                />
              )
            ) : null}
          </div>
        </div>
      </div>
    </aside>
  );
}
