'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { useMediaQuery, usePrefersReducedMotion } from '../hooks/useMediaQuery';
import { BoltFallback } from '../three/BoltFallback';
import { BoltFigure, type BoltFigureHandle } from '../three/BoltFigure';
import type { BoltClipId } from '../three/bolt-types';
import './bottom-robot.css';

const EDGE_PADDING = 12;
const WALK_SPEED = 42;
const FACING_FRONT = 0;
const FACING_RIGHT = Math.PI / 2;
const FACING_LEFT = -Math.PI / 2;
const FACE_FRONT_DURATION = 320;
const WAVE_DURATION = 3500;
const TURN_DURATION = 460;
const EMOTE_TAIL = 150;
const EMOTE_MIN_DELAY = 5500;
const EMOTE_MAX_DELAY = 11500;
const DESKTOP_QUERY = '(min-width: 1024px)';

interface RandomEmote {
  readonly clip: BoltClipId;
  readonly duration: number;
}

/** Playful clips Bolt can stop for between walks; wave is kept for the edges. */
const RANDOM_EMOTES: readonly RandomEmote[] = [
  { clip: 'dance', duration: 4000 },
  { clip: 'cheer', duration: 3000 },
  { clip: 'spin_jump', duration: 3000 },
  { clip: 'royal', duration: 3500 },
  { clip: 'kiss', duration: 3000 },
  { clip: 'riff', duration: 3500 },
  { clip: 'blast', duration: 3500 },
  { clip: 'talk', duration: 4000 },
  { clip: 'bow', duration: 3000 },
  { clip: 'shrug', duration: 2500 },
  { clip: 'moonwalk', duration: 3500 },
  { clip: 'turntable', duration: 4000 },
];

/**
 * Decorative Bolt companion that walks from one edge of the viewport to the
 * other, facing the direction of travel. On arrival it turns to the camera,
 * waves hello, turns toward the opposite edge and walks back. Between walks
 * it periodically stops to perform a random animation. It parks facing the
 * camera when the visitor prefers reduced motion.
 */
export function BottomRobot() {
  const trackRef = useRef<HTMLDivElement | null>(null);
  const figureRef = useRef<BoltFigureHandle | null>(null);
  const isDesktop = useMediaQuery(DESKTOP_QUERY);
  const reducedMotion = usePrefersReducedMotion();
  const [engineReady, setEngineReady] = useState(false);
  const handleReady = useCallback(() => setEngineReady(true), []);

  useEffect(() => {
    if (!isDesktop) return;
    const track = trackRef.current;
    if (!track) return;

    if (reducedMotion || !engineReady) {
      if (reducedMotion) {
        track.style.transform = '';
        track.classList.remove('is-waving', 'is-emoting');
        track.dataset.walking = 'false';
        track.dataset.direction = 'right';
      }
      return;
    }

    let raf = 0;
    let phaseTimer = 0;
    let emoteTimer = 0;
    let lastEmoteClip: BoltClipId | null = null;
    let lastTime = 0;
    let moving = true;
    let x = EDGE_PADDING;
    let heading: 1 | -1 = 1;
    let maxX = Math.max(
      EDGE_PADDING,
      window.innerWidth - track.offsetWidth - EDGE_PADDING,
    );

    const render = () => {
      track.style.transform = `translate3d(${x.toFixed(2)}px, 0, 0)`;
    };

    const measure = () => {
      maxX = Math.max(
        EDGE_PADDING,
        window.innerWidth - track.offsetWidth - EDGE_PADDING,
      );
      x = Math.min(Math.max(EDGE_PADDING, x), maxX);
      render();
    };

    const pauseAtEdge = () => {
      window.clearTimeout(emoteTimer);
      emoteTimer = 0;
      moving = false;
      track.dataset.walking = 'false';

      // Turn to face the viewer, then wave hello.
      figureRef.current?.setFacing(FACING_FRONT);
      phaseTimer = window.setTimeout(() => {
        track.classList.add('is-waving');
        figureRef.current?.play('wave');

        phaseTimer = window.setTimeout(() => {
          track.classList.remove('is-waving');

          // Turn toward the opposite edge before walking again.
          heading = heading === 1 ? -1 : 1;
          track.dataset.direction = heading === 1 ? 'right' : 'left';
          figureRef.current?.setFacing(
            heading === 1 ? FACING_RIGHT : FACING_LEFT,
          );

          phaseTimer = window.setTimeout(() => {
            moving = true;
            track.dataset.walking = 'true';
            figureRef.current?.play('walk', { loop: true });
            scheduleNextEmote();
          }, TURN_DURATION);
        }, WAVE_DURATION);
      }, FACE_FRONT_DURATION);
    };

    const pickEmote = (): RandomEmote | null => {
      const index = Math.floor(Math.random() * RANDOM_EMOTES.length);
      let emote = RANDOM_EMOTES[index];
      if (!emote) return null;
      if (emote.clip === lastEmoteClip) {
        emote = RANDOM_EMOTES[(index + 1) % RANDOM_EMOTES.length] ?? emote;
      }
      lastEmoteClip = emote.clip;
      return emote;
    };

    const scheduleNextEmote = () => {
      window.clearTimeout(emoteTimer);
      const delay =
        EMOTE_MIN_DELAY + Math.random() * (EMOTE_MAX_DELAY - EMOTE_MIN_DELAY);
      emoteTimer = window.setTimeout(() => {
        emoteTimer = 0;
        if (!moving) return;
        if (document.hidden) {
          scheduleNextEmote();
          return;
        }
        performEmote();
      }, delay);
    };

    const performEmote = () => {
      const emote = pickEmote();
      if (!emote) return;

      moving = false;
      track.dataset.walking = 'false';
      track.classList.add('is-emoting');
      figureRef.current?.setFacing(FACING_FRONT);

      phaseTimer = window.setTimeout(() => {
        figureRef.current?.play(emote.clip);

        phaseTimer = window.setTimeout(() => {
          track.classList.remove('is-emoting');
          figureRef.current?.setFacing(
            heading === 1 ? FACING_RIGHT : FACING_LEFT,
          );

          phaseTimer = window.setTimeout(() => {
            moving = true;
            track.dataset.walking = 'true';
            figureRef.current?.play('walk', { loop: true });
            scheduleNextEmote();
          }, TURN_DURATION);
        }, emote.duration + EMOTE_TAIL);
      }, FACE_FRONT_DURATION);
    };

    const frame = (now: number) => {
      if (!lastTime) lastTime = now;
      const delta = Math.min(now - lastTime, 250);
      lastTime = now;

      if (moving && !document.hidden) {
        const nextX = x + heading * WALK_SPEED * (delta / 1000);
        if (heading === 1 && nextX >= maxX) {
          x = maxX;
          render();
          pauseAtEdge();
        } else if (heading === -1 && nextX <= EDGE_PADDING) {
          x = EDGE_PADDING;
          render();
          pauseAtEdge();
        } else {
          x = nextX;
          render();
        }
      }

      raf = window.requestAnimationFrame(frame);
    };

    track.dataset.direction = 'right';
    track.dataset.walking = 'true';
    track.classList.remove('is-waving', 'is-emoting');
    render();
    figureRef.current?.setFacing(FACING_RIGHT, true);
    figureRef.current?.play('walk', { loop: true });
    scheduleNextEmote();
    window.addEventListener('resize', measure);
    raf = window.requestAnimationFrame(frame);

    return () => {
      window.cancelAnimationFrame(raf);
      window.clearTimeout(phaseTimer);
      window.clearTimeout(emoteTimer);
      window.removeEventListener('resize', measure);
    };
  }, [isDesktop, reducedMotion, engineReady]);

  if (!isDesktop) return null;

  return (
    <div className="bottom-robot" aria-hidden="true">
      <div
        ref={trackRef}
        className="bottom-robot__track"
        data-direction="right"
        data-walking="false"
      >
        <span className="bottom-robot__bubble">HELLO!</span>
        <span className="bottom-robot__shadow" />
        <div className="bottom-robot__pivot">
          <div className="bottom-robot__bob">
            {reducedMotion ? (
              <BoltFallback className="bolt-figure__fallback" />
            ) : (
              <BoltFigure
                variant="compact"
                greet={false}
                tilt={false}
                decorative
                controllerRef={figureRef}
                bootDelayMs={1400}
                onReady={handleReady}
                className="h-full w-full"
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
