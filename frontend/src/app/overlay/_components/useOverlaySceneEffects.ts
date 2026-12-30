'use client';

import { useEffect, useRef } from 'react';
import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import { isBoltClipId } from '../_lib/animation-clips';
import type { EventEffectId } from '../_lib/scene-config';
import type { OverlayCharacterHandle } from './OverlayCharacter';
import { prefersReducedMotion } from './fx-utils';

export function useOverlaySceneEffects(
  queuedId: string | null,
  queuedClip: BoltClipId | null,
  eventEffect: EventEffectId,
) {
  const sceneRef = useRef<HTMLDivElement>(null);
  const worldRef = useRef<HTMLDivElement>(null);
  const characterRef = useRef<OverlayCharacterHandle | null>(null);

  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    const update = () => {
      const bounds = scene.getBoundingClientRect();
      const unit = Math.max(0.5, Math.min(bounds.width, bounds.height) / 100);
      scene.style.setProperty('--obs-unit', `${unit}px`);
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(scene);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!queuedId || eventEffect !== 'shake') return;
    const world = worldRef.current;
    if (!world || prefersReducedMotion()) return;
    const animationEffect = world.animate(
      [
        { transform: 'translate3d(0, 0, 0) rotate(0deg)' },
        { transform: 'translate3d(-1.4%, 0.6%, 0) rotate(-0.6deg)' },
        { transform: 'translate3d(1.3%, -0.5%, 0) rotate(0.55deg)' },
        { transform: 'translate3d(-1%, 0.4%, 0) rotate(-0.4deg)' },
        { transform: 'translate3d(0.7%, -0.2%, 0) rotate(0.25deg)' },
        { transform: 'translate3d(0, 0, 0) rotate(0deg)' },
      ],
      { duration: 520, easing: 'ease-out' },
    );
    return () => animationEffect.cancel();
  }, [queuedId, eventEffect]);

  useEffect(() => {
    if (!queuedId) return;
    characterRef.current?.play(queuedClip ?? 'idle');
  }, [queuedId, queuedClip]);

  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      if (event.origin !== window.location.origin) return;
      const data: unknown = event.data;
      if (!data || typeof data !== 'object') return;
      const record = data as { type?: unknown; clip?: unknown };
      if (
        record.type !== 'donaraid:preview-clip' ||
        !isBoltClipId(record.clip)
      ) {
        return;
      }
      characterRef.current?.play(record.clip);
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, []);

  return { sceneRef, worldRef, characterRef };
}
