import { act } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  makeCharacter,
  makeOverlayAction,
  makePublicOverlay,
} from '@/shared/test/factories';
import { renderHookWithProviders } from '@/shared/test/render';
import { queryKeys } from '@/app/(dashboard)/_lib/api/queries';
import { useOverlaySocket } from './useOverlaySocket';

class MockWebSocket {
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSING = 2;
  static readonly CLOSED = 3;
  static instances: MockWebSocket[] = [];

  readonly url: string;
  readyState = MockWebSocket.CONNECTING;
  sent: string[] = [];
  closed = false;
  onopen: (() => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: (() => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;

  constructor(url: string) {
    this.url = url;
    MockWebSocket.instances.push(this);
  }

  send(data: string) {
    this.sent.push(data);
  }

  close() {
    this.closed = true;
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.({ code: 1000 } as CloseEvent);
  }

  open() {
    this.readyState = MockWebSocket.OPEN;
    this.onopen?.();
  }

  message(payload: unknown) {
    this.onmessage?.(
      new MessageEvent('message', { data: JSON.stringify(payload) }),
    );
  }

  rawMessage(data: string) {
    this.onmessage?.(new MessageEvent('message', { data }));
  }

  serverClose(code: number) {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.({ code } as CloseEvent);
  }
}

const originalWebSocket = globalThis.WebSocket;

describe('useOverlaySocket', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.stubGlobal('WebSocket', MockWebSocket);
  });

  afterEach(() => {
    vi.useRealTimers();
    if (originalWebSocket) {
      vi.stubGlobal('WebSocket', originalWebSocket);
    } else {
      vi.stubGlobal('WebSocket', undefined);
    }
  });

  it('handles snapshots, actions, pong, errors and acks', () => {
    const onAction = vi.fn();
    const onError = vi.fn();
    const { result, queryClient, unmount } = renderHookWithProviders(() =>
      useOverlaySocket('tok', { onAction, onError }),
    );
    const socket = MockWebSocket.instances[0]!;
    expect(socket.url).toContain('/api/v1/public/overlays/tok/ws');

    act(() => {
      socket.open();
      socket.message({
        type: 'snapshot',
        protocol_version: 2,
        overlay: makePublicOverlay({
          character: makeCharacter({ name: 'Ignored' }),
        }),
      });
      socket.rawMessage('not-json');
      socket.message('not-an-object');
      socket.message({
        type: 'snapshot',
        protocol_version: 1,
        overlay: makePublicOverlay({
          character: makeCharacter({ name: 'Pixel' }),
        }),
      });
    });
    const snapshot = queryClient.getQueryData(
      queryKeys.publicOverlay('tok'),
    ) as { character: { name: string } } | undefined;
    expect(snapshot?.character.name).toBe('Pixel');

    const action = makeOverlayAction();
    act(() => {
      socket.message({ type: 'action', action });
      socket.message({ type: 'action', action: { bad: true } });
      socket.message({ type: 'pong' });
      socket.message({ type: 'error', code: 'invalid_action_id' });
      socket.message({ type: 'unknown' });
    });
    expect(onAction).toHaveBeenCalledTimes(1);
    expect(onAction).toHaveBeenCalledWith(action);
    expect(onError).toHaveBeenCalledWith('invalid_action_id');

    act(() => result.current.acknowledge(action.action_id));
    expect(socket.sent).toEqual([
      JSON.stringify({ type: 'ack', action_id: action.action_id }),
    ]);

    act(() => socket.serverClose(1006));
    act(() => result.current.acknowledge(action.action_id));
    expect(socket.sent).toHaveLength(1);
    unmount();
  });

  it('reconnects with exponential backoff and stops on 1008 invalid token', () => {
    vi.useFakeTimers();
    const onAction = vi.fn();
    const { queryClient, unmount } = renderHookWithProviders(() =>
      useOverlaySocket('tok', { onAction }),
    );
    expect(MockWebSocket.instances).toHaveLength(1);
    const first = MockWebSocket.instances[0]!;

    act(() => first.serverClose(1011));
    act(() => {
      vi.advanceTimersByTime(999);
    });
    expect(MockWebSocket.instances).toHaveLength(1);
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    const second = MockWebSocket.instances[1]!;

    act(() => second.serverClose(1011));
    act(() => {
      vi.advanceTimersByTime(1999);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(MockWebSocket.instances).toHaveLength(3);
    const third = MockWebSocket.instances[2]!;
    act(() => third.open());

    const invalidate = vi.spyOn(queryClient, 'invalidateQueries');
    act(() => third.serverClose(1008));
    act(() => {
      vi.advanceTimersByTime(15_000);
    });
    expect(MockWebSocket.instances).toHaveLength(3);
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.publicOverlay('tok'),
    });

    unmount();
  });

  it('sends keepalive pings while open and cleans timers on unmount', () => {
    vi.useFakeTimers();
    const { unmount } = renderHookWithProviders(() => useOverlaySocket('tok'));
    const socket = MockWebSocket.instances[0]!;
    act(() => socket.open());
    act(() => {
      vi.advanceTimersByTime(25_000);
    });
    expect(socket.sent).toEqual(['ping']);
    unmount();
    expect(socket.closed).toBe(true);
  });
});
