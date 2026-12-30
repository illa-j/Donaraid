import { act, screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeCharacter, makePublicOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { OverlayView } from './OverlayView';

const { playMock } = vi.hoisted(() => ({ playMock: vi.fn() }));

vi.mock('@/app/(marketing)/_components/three/useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    ready: true,
    failed: false,
    play: playMock,
    setFacing: vi.fn(),
  }),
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
    expect(screen.getByRole('alert')).toHaveTextContent('Overlay unavailable');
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

  it('renders the live scene, applies WebSocket snapshots and cleans up', async () => {
    const token = 'a'.repeat(64);
    const { unmount } = renderWithProviders(<OverlayView token={token} />);

    expect(
      await screen.findByRole('img', { name: 'Bolt, 3D character' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for live session',
    );
    expect(MockWebSocket.instances).toHaveLength(1);
    const socket = MockWebSocket.instances[0]!;
    expect(socket.url).toContain(`/api/v1/public/overlays/${token}/ws`);

    act(() => {
      socket.open();
      socket.message({
        type: 'snapshot',
        overlay: makePublicOverlay({
          id: 'ovl-1',
          character: makeCharacter({ name: 'Pixel' }),
        }),
      });
    });

    expect(
      await screen.findByRole('img', { name: 'Pixel, 3D character' }),
    ).toBeInTheDocument();
    act(() => socket.message({ type: 'snapshot', overlay: { bad: true } }));
    expect(
      screen.getByRole('img', { name: 'Pixel, 3D character' }),
    ).toBeInTheDocument();

    unmount();
    expect(socket.closed).toBe(true);
  });
});
