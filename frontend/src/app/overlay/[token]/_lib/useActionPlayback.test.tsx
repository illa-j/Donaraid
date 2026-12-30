import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { makeOverlayAction } from '@/shared/test/factories';
import {
  resolveActionDurationMs,
  useActionPlayback,
} from './useActionPlayback';

describe('useActionPlayback', () => {
  it('deduplicates actions, queues them and acks with duration fallback', () => {
    vi.useFakeTimers();
    const acknowledge = vi.fn();
    const getClipName = vi.fn(() => null);
    const { result } = renderHook(() =>
      useActionPlayback(acknowledge, { getClipName, availableClips: [] }),
    );
    const first = makeOverlayAction({
      action_id: 'act-1',
      duration_ms: 500,
    });
    const second = makeOverlayAction({
      action_id: 'act-2',
      duration_ms: null,
    });

    act(() => {
      result.current.receiveAction(first);
      result.current.receiveAction(first);
      result.current.receiveAction(second);
    });
    expect(result.current.activeAction?.action_id).toBe('act-1');
    expect(acknowledge).not.toHaveBeenCalled();

    act(() => {
      vi.advanceTimersByTime(499);
    });
    expect(acknowledge).not.toHaveBeenCalled();
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(acknowledge).toHaveBeenCalledWith('act-1');
    expect(result.current.activeAction?.action_id).toBe('act-2');

    act(() => {
      vi.advanceTimersByTime(2999);
    });
    expect(acknowledge).toHaveBeenCalledTimes(1);
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(acknowledge).toHaveBeenCalledWith('act-2');
    expect(result.current.activeAction).toBeNull();
    expect(resolveActionDurationMs({ duration_ms: null })).toBe(3000);
    expect(resolveActionDurationMs({ duration_ms: 0 })).toBe(3000);
    expect(resolveActionDurationMs({ duration_ms: 1200 })).toBe(1200);
  });

  it('acks when the requested clip finishes and ignores other clips or duplicates', () => {
    vi.useFakeTimers();
    const acknowledge = vi.fn();
    const getClipName = vi.fn((action) =>
      action.animation_id === 'anim-clip' ? 'spin_kick' : null,
    );
    const { result } = renderHook(() =>
      useActionPlayback(acknowledge, {
        getClipName,
        availableClips: ['idle', 'spin_kick'],
      }),
    );
    const action = makeOverlayAction({
      action_id: 'act-clip',
      animation_id: 'anim-clip',
      duration_ms: 9000,
    });

    act(() => result.current.receiveAction(action));
    act(() => {
      vi.advanceTimersByTime(9000);
    });
    expect(acknowledge).not.toHaveBeenCalled();

    act(() => result.current.handleClipFinished('other_clip'));
    expect(acknowledge).not.toHaveBeenCalled();
    act(() => result.current.handleClipFinished('spin_kick'));
    expect(acknowledge).toHaveBeenCalledTimes(1);
    expect(acknowledge).toHaveBeenCalledWith('act-clip');
    expect(result.current.activeAction).toBeNull();
    act(() => result.current.handleClipFinished('spin_kick'));
    expect(acknowledge).toHaveBeenCalledTimes(1);
  });

  it('switches from fallback timer to clip completion when clips become available', () => {
    vi.useFakeTimers();
    const acknowledge = vi.fn();
    const getClipName = vi.fn(() => 'spin_kick');
    const { result, rerender } = renderHook(
      ({ availableClips }: { readonly availableClips: readonly string[] }) =>
        useActionPlayback(acknowledge, { getClipName, availableClips }),
      { initialProps: { availableClips: [] as readonly string[] } },
    );
    const action = makeOverlayAction({
      action_id: 'act-late',
      animation_id: 'anim-clip',
      duration_ms: 5000,
    });
    act(() => result.current.receiveAction(action));
    rerender({ availableClips: ['spin_kick'] });
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(acknowledge).not.toHaveBeenCalled();
    act(() => result.current.handleClipFinished('spin_kick'));
    expect(acknowledge).toHaveBeenCalledWith('act-late');
  });

  it('re-acknowledges a completed action resent after reconnect without replaying it', () => {
    vi.useFakeTimers();
    const acknowledge = vi.fn();
    const { result } = renderHook(() =>
      useActionPlayback(acknowledge, { getClipName: () => null }),
    );
    const action = makeOverlayAction({
      action_id: 'act-retry',
      duration_ms: 100,
    });
    act(() => result.current.receiveAction(action));
    act(() => {
      vi.advanceTimersByTime(100);
    });
    expect(acknowledge).toHaveBeenCalledTimes(1);
    expect(result.current.activeAction).toBeNull();

    act(() => result.current.receiveAction(action));
    expect(acknowledge).toHaveBeenCalledTimes(2);
    expect(acknowledge).toHaveBeenLastCalledWith('act-retry');
    expect(result.current.activeAction).toBeNull();
  });
});
