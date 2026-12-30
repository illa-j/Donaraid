import { act, render } from '@testing-library/react';
import { useEffect } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { EventEffectId } from '../_lib/scene-config';
import { useOverlaySceneEffects } from './useOverlaySceneEffects';

let latestRefs: ReturnType<typeof useOverlaySceneEffects> | null = null;
let resizeCallback: (() => void) | null = null;
const observe = vi.fn();
const disconnect = vi.fn();

class CapturingResizeObserver {
  constructor(callback: () => void) {
    resizeCallback = callback;
  }
  observe = observe;
  disconnect = disconnect;
  unobserve = vi.fn();
}

function Harness({
  queuedId,
  queuedClip,
  eventEffect,
}: {
  readonly queuedId: string | null;
  readonly queuedClip: string | null;
  readonly eventEffect: EventEffectId;
}) {
  const { sceneRef, worldRef, characterRef } = useOverlaySceneEffects(
    queuedId,
    queuedClip,
    eventEffect,
  );
  useEffect(() => {
    latestRefs = { sceneRef, worldRef, characterRef };
  });
  return (
    <div ref={sceneRef}>
      <div ref={worldRef} />
    </div>
  );
}

const originalResizeObserver = globalThis.ResizeObserver;

describe('useOverlaySceneEffects', () => {
  beforeEach(() => {
    latestRefs = null;
    resizeCallback = null;
    observe.mockClear();
    disconnect.mockClear();
    vi.stubGlobal('ResizeObserver', CapturingResizeObserver);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    if (originalResizeObserver) {
      vi.stubGlobal('ResizeObserver', originalResizeObserver);
    }
    vi.restoreAllMocks();
  });

  it('tracks the scene unit from ResizeObserver and cleans it up', () => {
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({
      width: 1000,
      height: 500,
      top: 0,
      left: 0,
      right: 1000,
      bottom: 500,
      x: 0,
      y: 0,
      toJSON: () => ({}),
    } as DOMRect);
    const { unmount } = render(
      <Harness queuedId={null} queuedClip={null} eventEffect="none" />,
    );
    const scene = latestRefs!.sceneRef.current!;
    expect(scene.style.getPropertyValue('--obs-unit')).toBe('5px');
    expect(observe).toHaveBeenCalledWith(scene);

    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({
      width: 320,
      height: 640,
      top: 0,
      left: 0,
      right: 320,
      bottom: 640,
      x: 0,
      y: 0,
      toJSON: () => ({}),
    } as DOMRect);
    act(() => resizeCallback?.());
    expect(scene.style.getPropertyValue('--obs-unit')).toBe('3.2px');
    unmount();
    expect(disconnect).toHaveBeenCalledTimes(1);
  });

  it('plays queued clips, runs shake animations and respects reduced motion', () => {
    const animate = vi.spyOn(Element.prototype, 'animate');
    const cancel = vi.fn();
    animate.mockReturnValue({
      cancel,
      finished: Promise.resolve(),
      play: vi.fn(),
      pause: vi.fn(),
    } as unknown as Animation);
    const { rerender, unmount } = render(
      <Harness queuedId="evt-1" queuedClip="kiss" eventEffect="shake" />,
    );
    const play = vi.fn();
    latestRefs!.characterRef.current = { play };
    expect(animate).toHaveBeenCalledWith(
      expect.any(Array),
      expect.objectContaining({ duration: 520, easing: 'ease-out' }),
    );
    rerender(
      <Harness queuedId="evt-2" queuedClip="wave" eventEffect="shake" />,
    );
    expect(play).toHaveBeenCalledWith('wave');
    rerender(<Harness queuedId="evt-3" queuedClip={null} eventEffect="none" />);
    expect(play).toHaveBeenCalledWith('idle');
    expect(play).toHaveBeenCalledTimes(2);
    unmount();
    expect(cancel).toHaveBeenCalled();

    const matchMedia = vi.mocked(window.matchMedia);
    matchMedia.mockImplementation(
      (query: string) =>
        ({
          matches: query.includes('prefers-reduced-motion'),
          media: query,
          onchange: null,
          addListener: vi.fn(),
          removeListener: vi.fn(),
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
          dispatchEvent: vi.fn(),
        }) as unknown as MediaQueryList,
    );
    animate.mockClear();
    render(<Harness queuedId="evt-4" queuedClip="blast" eventEffect="shake" />);
    expect(animate).not.toHaveBeenCalled();
  });

  it('plays preview clips from same-origin messages and removes the listener', () => {
    const { unmount } = render(
      <Harness queuedId={null} queuedClip={null} eventEffect="none" />,
    );
    const play = vi.fn();
    latestRefs!.characterRef.current = { play };
    const dispatch = (origin: string, data: unknown) => {
      act(() => {
        window.dispatchEvent(new MessageEvent('message', { origin, data }));
      });
    };

    dispatch('https://evil.example', {
      type: 'donaraid:preview-clip',
      clip: 'wave',
    });
    dispatch(window.location.origin, 'not-an-object');
    dispatch(window.location.origin, {
      type: 'other',
      clip: 'wave',
    });
    dispatch(window.location.origin, {
      type: 'donaraid:preview-clip',
      clip: '   ',
    });
    dispatch(window.location.origin, {
      type: 'donaraid:preview-clip',
      clip: 42,
    });
    expect(play).not.toHaveBeenCalled();

    dispatch(window.location.origin, {
      type: 'donaraid:preview-clip',
      clip: 'spin_kick',
    });
    expect(play).toHaveBeenCalledWith('spin_kick');
    unmount();
    dispatch(window.location.origin, {
      type: 'donaraid:preview-clip',
      clip: 'kiss',
    });
    expect(play).toHaveBeenCalledTimes(1);
  });
});
