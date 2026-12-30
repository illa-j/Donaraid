import { act, screen, waitFor } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeCharacter, makePublicOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { OverlayView } from './OverlayView';

const { playMock, engineState } = vi.hoisted(() => ({
  playMock: vi.fn(),
  engineState: {
    clips: [] as readonly string[],
    onClipFinished: null as ((clip: string) => void) | null,
  },
}));

vi.mock('@/app/(marketing)/_components/three/useBoltEngine', () => ({
  useBoltEngine: (options?: {
    readonly onClipFinished?: (clip: string) => void;
  }) => {
    engineState.onClipFinished = options?.onClipFinished ?? null;
    return {
      containerRef: { current: null },
      ready: true,
      failed: false,
      clips: engineState.clips,
      play: playMock,
      setFacing: vi.fn(),
    };
  },
}));

vi.mock('@/app/overlay/_components/AmbientEffects', () => ({
  AmbientEffects: () => null,
}));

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

  serverClose(code: number) {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.({ code } as CloseEvent);
  }
}

const originalWebSocket = globalThis.WebSocket;

describe('OverlayView', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    engineState.clips = [];
    engineState.onClipFinished = null;
    vi.stubGlobal('WebSocket', MockWebSocket);
  });

  afterEach(() => {
    if (originalWebSocket) {
      vi.stubGlobal('WebSocket', originalWebSocket);
    } else {
      vi.stubGlobal('WebSocket', undefined);
    }
  });

  it('renders not-found, generic error and inactive states', async () => {
    const missing = renderWithProviders(<OverlayView token="missing-token" />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Overlay unavailable',
    );
    expect(
      screen.getByText(/inactive or the browser-source token/),
    ).toBeInTheDocument();
    missing.unmount();

    server.use(
      http.get('*/api/v1/public/overlays/:token', () =>
        HttpResponse.json({ detail: 'boom' }, { status: 500 }),
      ),
    );
    const failed = renderWithProviders(<OverlayView token="error-token" />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Overlay unavailable',
    );
    expect(
      screen.getByText(/Could not load this overlay from the API/),
    ).toBeInTheDocument();
    failed.unmount();

    server.use(
      http.get('*/api/v1/public/overlays/:token', () =>
        HttpResponse.json(makePublicOverlay({ is_active: false })),
      ),
    );
    renderWithProviders(<OverlayView token="paused-token" />);
    expect(await screen.findByText('Overlay paused')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      'This overlay is inactive.',
    );
  });

  it('renders the live scene, applies protocol v1 snapshots and cleans up', async () => {
    const token = 'a'.repeat(64);
    const { unmount } = renderWithProviders(<OverlayView token={token} />);

    expect(
      await screen.findByRole('img', { name: 'Bolt, 3D character' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for events',
    );
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0]!;
    expect(socket.url).toContain(`/api/v1/public/overlays/${token}/ws`);

    act(() => {
      socket.open();
      socket.message({
        type: 'snapshot',
        protocol_version: 1,
        overlay: makePublicOverlay({
          id: 'ovl-1',
          character: makeCharacter({ name: 'Pixel' }),
        }),
      });
    });

    expect(
      await screen.findByRole('img', { name: 'Pixel, 3D character' }),
    ).toBeInTheDocument();
    act(() => {
      socket.message({
        type: 'snapshot',
        protocol_version: 2,
        overlay: makePublicOverlay({
          character: makeCharacter({ name: 'Wrong' }),
        }),
      });
      socket.message({
        type: 'snapshot',
        protocol_version: 1,
        overlay: { bad: true },
      });
    });
    expect(
      screen.getByRole('img', { name: 'Pixel, 3D character' }),
    ).toBeInTheDocument();

    unmount();
    expect(socket.closed).toBe(true);
  });

  it('plays server actions once, acks after playback and tolerates protocol errors', async () => {
    const token = 'b'.repeat(64);
    renderWithProviders(<OverlayView token={token} />);
    await screen.findByRole('img', { name: 'Bolt, 3D character' });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0]!;
    const action = {
      action_id: 'act-1',
      animation_id: 'anim-1',
      line: 'Server line',
      duration_ms: 30,
      priority: 10,
      expires_at: null,
    };

    act(() => {
      socket.open();
      socket.message({ type: 'action', action });
      socket.message({ type: 'action', action });
      socket.message({ type: 'pong' });
      socket.message({ type: 'error', code: 'invalid_action_id' });
      socket.message({ type: 'action', action: { bad: true } });
    });

    expect(await screen.findByText('Server line')).toBeInTheDocument();
    expect(screen.getByText('Plays animation: Wave hello')).toBeInTheDocument();

    await waitFor(() =>
      expect(socket.sent).toContain(
        JSON.stringify({ type: 'ack', action_id: 'act-1' }),
      ),
    );
    expect(socket.sent).toHaveLength(1);
    await waitFor(() => expect(screen.queryByText('Server line')).toBeNull());
    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for events',
    );

    act(() => {
      socket.message({ type: 'action', action });
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 60));
    });
    expect(socket.sent).toHaveLength(2);
    expect(socket.sent.at(-1)).toBe(
      JSON.stringify({ type: 'ack', action_id: 'act-1' }),
    );
    expect(screen.queryByText('Server line')).toBeNull();
  });

  it('acks as soon as the loaded model finishes the action clip', async () => {
    engineState.clips = ['idle', 'wave'];
    const token = 'c'.repeat(64);
    renderWithProviders(<OverlayView token={token} />);
    await screen.findByRole('img', { name: 'Bolt, 3D character' });
    await waitFor(() => expect(MockWebSocket.instances).toHaveLength(1));
    const socket = MockWebSocket.instances[0]!;

    act(() => {
      socket.open();
      socket.message({
        type: 'action',
        action: {
          action_id: 'act-fast',
          animation_id: 'anim-1',
          line: 'Clip line',
          duration_ms: 60000,
          priority: 10,
          expires_at: null,
        },
      });
    });
    expect(await screen.findByText('Clip line')).toBeInTheDocument();
    expect(socket.sent).toHaveLength(0);

    act(() => {
      engineState.onClipFinished?.('wave');
    });
    await waitFor(() =>
      expect(socket.sent).toContain(
        JSON.stringify({ type: 'ack', action_id: 'act-fast' }),
      ),
    );
    await waitFor(() => expect(screen.queryByText('Clip line')).toBeNull());
  });
});
