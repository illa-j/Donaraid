import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { toAnimation, toLiveTrigger } from '../../_lib/api/adapters';
import { makeAnimation, makeLiveTrigger } from '@/shared/test/factories';
import { createDefaultOverlaySettings } from '@/app/overlay/_lib/scene-config';
import { usePreviewControls } from './usePreviewControls';

function postMessageSpy() {
  const postMessage = vi.fn();
  return postMessage;
}

describe('usePreviewControls', () => {
  it('syncs preview state, posts control messages and resolves preset/custom notices', () => {
    const liveTriggers = [toLiveTrigger(makeLiveTrigger())];
    const animations = [toAnimation(makeAnimation())];
    const effects = createDefaultOverlaySettings().effects;
    const { result, rerender } = renderHook(
      ({ characterId }) =>
        usePreviewControls({
          characterId,
          effects,
          liveTriggers,
          animations,
        }),
      { initialProps: { characterId: 'char-1' } },
    );
    const first = result.current;
    rerender({ characterId: 'char-1' });
    expect(result.current).toBe(first);
    expect(result.current.sendPreviewClip).toBe(first.sendPreviewClip);
    expect(result.current.handlePreviewPreset).toBe(first.handlePreviewPreset);

    const postMessage = postMessageSpy();
    (result.current.previewFrameRef as { current: unknown }).current = {
      contentWindow: { postMessage },
    };

    act(() => result.current.sendPreviewClip('kiss'));
    expect(postMessage).toHaveBeenCalledWith(
      { type: 'donaraid:preview-clip', clip: 'kiss' },
      window.location.origin,
    );

    act(() =>
      result.current.handlePreviewPreset({
        key: 'rose',
        name: 'Rose',
        eventType: 'gift',
        quantity: 1,
        coinValue: 1,
      }),
    );
    expect(result.current.previewNotice).toMatchObject({
      tone: 'ok',
    });
    expect(result.current.previewNotice?.text).toContain(
      'Preview sent: Rose → Rose',
    );
    expect(postMessage).toHaveBeenLastCalledWith(
      expect.objectContaining({
        type: 'donaraid:preview-event',
        trigger: expect.objectContaining({ id: 'trg-1' }),
      }),
      window.location.origin,
    );

    const callsAfterPreset = postMessage.mock.calls.length;
    act(() => {
      result.current.setCustomEventType('gift');
      result.current.setCustomEventKey('galaxy');
      result.current.setCustomActor('mira');
    });
    act(() => result.current.handleCustomPreview());
    expect(result.current.previewNotice).toMatchObject({
      tone: 'error',
    });
    expect(result.current.previewNotice?.text).toContain(
      'No enabled trigger matches',
    );
    expect(postMessage.mock.calls.length).toBe(callsAfterPreset);

    act(() => result.current.setPreviewNotice(null));
    expect(result.current.previewNotice).toBeNull();

    act(() => {
      result.current.setPreviewPlatform('youtube');
      result.current.setPreviewClip('wave');
      result.current.setAspect('16:9');
    });
    expect(result.current.previewPlatform).toBe('youtube');
    expect(result.current.previewClip).toBe('wave');
    expect(result.current.aspect).toBe('16:9');
    expect(result.current.frameClass).toContain('aspect-video');
    expect(result.current.previewClips).toEqual([
      { id: 'wave', label: 'Wave hello' },
    ]);
  });

  it('builds preview clips from character animations and falls back when empty', () => {
    const animations = [
      toAnimation(
        makeAnimation({
          id: 'anim-custom',
          name: 'Spin kick',
          clip_name: 'spin_kick',
        }),
      ),
      toAnimation(
        makeAnimation({
          id: 'anim-other',
          character_id: 'char-2',
          name: 'Other character',
          clip_name: 'other_clip',
        }),
      ),
      toAnimation(
        makeAnimation({
          id: 'anim-legacy',
          name: 'Legacy wave',
          clip_name: null,
        }),
      ),
    ];
    const effects = createDefaultOverlaySettings().effects;
    const { result, rerender } = renderHook(
      ({ items }: { readonly items: typeof animations }) =>
        usePreviewControls({
          characterId: 'char-1',
          effects,
          liveTriggers: [],
          animations: items,
        }),
      { initialProps: { items: animations } },
    );
    expect(result.current.previewClips).toEqual([
      { id: 'spin_kick', label: 'Spin kick' },
    ]);
    expect(result.current.previewClip).toBe('spin_kick');

    rerender({ items: [] });
    expect(result.current.previewClips.length).toBeGreaterThanOrEqual(12);
    expect(result.current.previewClip).toBe('wave');
  });
});
