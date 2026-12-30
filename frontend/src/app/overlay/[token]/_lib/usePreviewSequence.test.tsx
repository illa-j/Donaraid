import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import {
  toAnimation,
  toLiveTrigger,
} from '@/app/(dashboard)/_lib/api/adapters';
import { makeAnimation, makeLiveTrigger } from '@/shared/test/factories';
import { createDefaultOverlaySettings } from '../../_lib/scene-config';
import { usePreviewSequence } from './usePreviewSequence';

describe('usePreviewSequence', () => {
  it('ignores foreign/invalid messages and resolves a preview cue until timeout', () => {
    vi.useFakeTimers();
    const animations = [toAnimation(makeAnimation())];
    const effects = createDefaultOverlaySettings().effects;
    const { result, unmount } = renderHook(() =>
      usePreviewSequence(animations, effects),
    );
    expect(result.current).toBeNull();

    const trigger = toLiveTrigger(makeLiveTrigger());
    const event = {
      event_id: 'preview_1',
      platform: 'tiktok_live',
      event_type: 'gift',
      event_key: 'rose',
      event_name: 'Rose',
      actor_username: '@mira',
      quantity: 1,
      coin_value: 1,
      amount: null,
      currency: null,
    };
    const dispatch = (origin: string, data: unknown) => {
      act(() => {
        window.dispatchEvent(new MessageEvent('message', { origin, data }));
      });
    };

    dispatch('https://evil.example', {
      type: 'donaraid:preview-event',
      event,
      trigger,
    });
    expect(result.current).toBeNull();

    dispatch(window.location.origin, {
      type: 'donaraid:preview-event',
      event: { ...event, event_key: '  ' },
      trigger,
    });
    expect(result.current).toBeNull();

    dispatch(window.location.origin, {
      type: 'donaraid:preview-event',
      event,
      trigger,
      animation: null,
    });
    expect(result.current).toMatchObject({
      id: 'preview_1',
      meta: 'Rose · mira',
      line: 'Aww, a rose for me?',
      effect: 'confetti',
    });
    expect(result.current?.animation?.name).toBe('Wave hello');

    act(() => {
      vi.advanceTimersByTime(2799);
    });
    expect(result.current).not.toBeNull();
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(result.current).toBeNull();

    dispatch(window.location.origin, {
      type: 'donaraid:preview-event',
      event: { ...event, event_id: 'preview_2' },
      trigger,
      animation: {
        ...toAnimation(makeAnimation({ name: 'Custom clip' })),
        clip_name: 'spin_kick',
        is_loop: true,
      },
    });
    expect(result.current?.id).toBe('preview_2');
    expect(result.current?.animation?.name).toBe('Custom clip');
    expect(result.current?.animation?.clip_name).toBe('spin_kick');
    expect(result.current?.animation?.is_loop).toBe(true);
    unmount();
  });

  it('returns null when required preview fields are malformed', () => {
    const { result } = renderHook(() =>
      usePreviewSequence([], createDefaultOverlaySettings().effects),
    );
    act(() => {
      window.dispatchEvent(
        new MessageEvent('message', {
          origin: window.location.origin,
          data: { type: 'donaraid:preview-event', event: {}, trigger: {} },
        }),
      );
    });
    expect(result.current).toBeNull();
  });
});
