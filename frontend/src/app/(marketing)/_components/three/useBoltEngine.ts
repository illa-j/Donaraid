'use client';

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type RefObject,
} from 'react';
import type {
  BoltClipId,
  BoltEngine,
  BoltPlayOptions,
  BoltVariant,
} from './bolt-types';

export interface UseBoltEngineOptions {
  readonly variant: BoltVariant;
  readonly greet?: boolean;
  readonly tilt?: boolean;
  readonly rootMargin?: string;
  /** CSS class applied to the canvas created and managed by the hook. */
  readonly canvasClassName?: string;
  /** Boot immediately on mount instead of waiting for the element to near the viewport. */
  readonly eager?: boolean;
  /** Optional delay before booting (lets critical content paint first). */
  readonly bootDelayMs?: number;
  /** Optional glTF/GLB source; defaults to the bundled Bolt model. */
  readonly modelUrl?: string;
  readonly onReady?: () => void;
  readonly onClipChange?: (clip: BoltClipId) => void;
}

export interface UseBoltEngineResult {
  readonly containerRef: RefObject<HTMLDivElement | null>;
  readonly ready: boolean;
  readonly failed: boolean;
  readonly play: (clip: BoltClipId, options?: BoltPlayOptions) => void;
  readonly setFacing: (yaw: number, immediate?: boolean) => void;
}

const UNLOAD_MARGIN = '1200px 0px';

/**
 * Lifecycle wrapper around the lazy Three.js Bolt engine shared by the preset
 * card, the hero / rail / CTA figures and the live-demo stream frame.
 *
 * - Boots three.js + `bolt.glb` only when the container nears the viewport.
 * - Creates a fresh canvas per engine and removes it on dispose, so far
 *   offscreen figures release their WebGL context and GPU memory.
 * - Queues `play()` / `setFacing()` calls made before the engine is ready.
 * - Reports mount/load failures via `failed` so callers can show a fallback.
 */
export function useBoltEngine({
  variant,
  greet = true,
  tilt = true,
  rootMargin = '260px 0px',
  canvasClassName,
  eager = false,
  bootDelayMs = 0,
  modelUrl,
  onReady,
  onClipChange,
}: UseBoltEngineOptions): UseBoltEngineResult {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const engineRef = useRef<BoltEngine | null>(null);
  const pendingRef = useRef<{
    clip: BoltClipId;
    options?: BoltPlayOptions;
  } | null>(null);
  const pendingFacingRef = useRef<{
    yaw: number;
    immediate?: boolean;
  } | null>(null);
  const onReadyRef = useRef(onReady);
  const onClipChangeRef = useRef(onClipChange);
  const failedRef = useRef(false);

  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    onReadyRef.current = onReady;
    onClipChangeRef.current = onClipChange;
  });

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let cancelled = false;
    let engine: BoltEngine | null = null;
    let canvas: HTMLCanvasElement | null = null;
    let abort: AbortController | null = null;
    let bootTimer = 0;
    let loading = false;
    let nearObserver: IntersectionObserver | null = null;
    let farObserver: IntersectionObserver | null = null;

    const clearBootTimer = () => {
      if (bootTimer) {
        window.clearTimeout(bootTimer);
        bootTimer = 0;
      }
    };

    const disposeEngine = () => {
      clearBootTimer();
      abort?.abort();
      abort = null;
      loading = false;
      if (engine) {
        engine.dispose();
        engine = null;
        if (!cancelled) onClipChangeRef.current?.('idle');
      }
      engineRef.current = null;
      if (canvas) {
        canvas.remove();
        canvas = null;
      }
      if (!cancelled) setReady(false);
    };

    const start = async () => {
      if (loading || engine || failedRef.current) return;
      loading = true;
      const attemptAbort = new AbortController();
      abort = attemptAbort;

      try {
        const { createBoltEngine } = await import('./bolt-engine');
        if (cancelled || attemptAbort.signal.aborted) return;

        const nextCanvas = document.createElement('canvas');
        nextCanvas.setAttribute('aria-hidden', 'true');
        if (canvasClassName) nextCanvas.className = canvasClassName;
        container.appendChild(nextCanvas);
        canvas = nextCanvas;

        const created = await createBoltEngine({
          canvas: nextCanvas,
          container,
          reducedMotion: window.matchMedia('(prefers-reduced-motion: reduce)')
            .matches,
          variant,
          modelUrl,
          greet,
          tilt,
          signal: attemptAbort.signal,
          onReady: () => {
            if (cancelled || attemptAbort.signal.aborted) return;
            setReady(true);
            onReadyRef.current?.();
          },
          onClipChange: (clip) => {
            if (!cancelled && !attemptAbort.signal.aborted) {
              onClipChangeRef.current?.(clip);
            }
          },
        });

        if (cancelled || attemptAbort.signal.aborted) {
          created.dispose();
          if (canvas === nextCanvas) {
            nextCanvas.remove();
            canvas = null;
          }
          return;
        }

        loading = false;
        abort = null;
        engine = created;
        engineRef.current = created;

        const pending = pendingRef.current;
        if (pending) {
          pendingRef.current = null;
          created.play(pending.clip, pending.options);
        }

        const pendingFacing = pendingFacingRef.current;
        if (pendingFacing) {
          pendingFacingRef.current = null;
          created.setFacing(pendingFacing.yaw, pendingFacing.immediate);
        }
      } catch (error) {
        if (cancelled || attemptAbort.signal.aborted) {
          loading = false;
          return;
        }
        if (error instanceof DOMException && error.name === 'AbortError') {
          loading = false;
          return;
        }
        loading = false;
        failedRef.current = true;
        setFailed(true);
        if (canvas) {
          canvas.remove();
          canvas = null;
        }
      }
    };

    const scheduleStart = () => {
      if (engine || loading || failedRef.current || bootTimer) return;
      if (cancelled) return;
      if (bootDelayMs > 0) {
        bootTimer = window.setTimeout(() => {
          bootTimer = 0;
          void start();
        }, bootDelayMs);
      } else {
        void start();
      }
    };

    if (eager || typeof IntersectionObserver === 'undefined') {
      scheduleStart();
    } else {
      nearObserver = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => entry.isIntersecting)) {
            scheduleStart();
          }
        },
        { rootMargin },
      );
      nearObserver.observe(container);

      // Recycle far-offscreen engines so only nearby figures hold a WebGL
      // context and GPU buffers.
      farObserver = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => !entry.isIntersecting)) {
            disposeEngine();
          }
        },
        { rootMargin: UNLOAD_MARGIN },
      );
      farObserver.observe(container);
    }

    return () => {
      cancelled = true;
      disposeEngine();
      nearObserver?.disconnect();
      farObserver?.disconnect();
    };
  }, [
    variant,
    modelUrl,
    greet,
    tilt,
    rootMargin,
    canvasClassName,
    eager,
    bootDelayMs,
  ]);

  const play = useCallback((clip: BoltClipId, options?: BoltPlayOptions) => {
    const engine = engineRef.current;
    if (engine) {
      pendingRef.current = null;
      engine.play(clip, options);
    } else {
      pendingRef.current = { clip, options };
    }
  }, []);

  const setFacing = useCallback((yaw: number, immediate = false) => {
    const engine = engineRef.current;
    if (engine) {
      engine.setFacing(yaw, immediate);
    } else {
      pendingFacingRef.current = { yaw, immediate };
    }
  }, []);

  return { containerRef, ready, failed, play, setFacing };
}
