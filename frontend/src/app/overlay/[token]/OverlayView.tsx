'use client';

import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useOverlaySettings } from '@/app/(dashboard)/_lib/selectors';
import {
  queryKeys,
  usePublicOverlay,
} from '@/app/(dashboard)/_lib/api/queries';
import { publicOverlayDtoSchema } from '@/app/(dashboard)/_lib/api/schemas';
import { toAnimation, toCharacter } from '@/app/(dashboard)/_lib/api/adapters';
import { ApiError } from '@/shared/api/client';
import { OverlayLiveView } from './_components/OverlayLiveView';

function resolveSocketUrl(token: string): string {
  const configured = (
    process.env.NEXT_PUBLIC_WS_ORIGIN ?? 'http://localhost:8000'
  )
    .trim()
    .replace(/\/+$/, '');
  const wsOrigin = configured
    .replace(/^https:\/\//, 'wss://')
    .replace(/^http:\/\//, 'ws://');
  return `${wsOrigin}/api/v1/public/overlays/${encodeURIComponent(token)}/ws`;
}

function useOverlaySocket(token: string): void {
  const queryClient = useQueryClient();
  useEffect(() => {
    if (typeof WebSocket === 'undefined') return;
    let closed = false;
    let socket: WebSocket | null = null;
    let retryCount = 0;
    let retryTimer: number | null = null;
    let pingTimer: number | null = null;

    const scheduleReconnect = () => {
      if (closed) return;
      const delay = Math.min(15000, 1000 * 2 ** retryCount);
      retryCount += 1;
      retryTimer = window.setTimeout(connect, delay);
    };

    const connect = () => {
      if (closed) return;
      try {
        socket = new WebSocket(resolveSocketUrl(token));
      } catch {
        scheduleReconnect();
        return;
      }
      socket.onopen = () => {
        retryCount = 0;
        pingTimer = window.setInterval(() => {
          if (socket?.readyState === WebSocket.OPEN) socket.send('ping');
        }, 25000);
      };
      socket.onmessage = (event) => {
        let data: unknown;
        try {
          data = JSON.parse(String(event.data));
        } catch {
          return;
        }
        if (!data || typeof data !== 'object') return;
        const record = data as { type?: unknown; overlay?: unknown };
        if (record.type === 'snapshot' && record.overlay) {
          const parsed = publicOverlayDtoSchema.safeParse(record.overlay);
          if (parsed.success) {
            queryClient.setQueryData(
              queryKeys.publicOverlay(token),
              parsed.data,
            );
          }
        }
      };
      socket.onerror = () => {
        socket?.close();
      };
      socket.onclose = (event) => {
        if (pingTimer !== null) {
          window.clearInterval(pingTimer);
          pingTimer = null;
        }
        socket = null;
        if (closed) return;
        if (event.code === 1008) {
          void queryClient.invalidateQueries({
            queryKey: queryKeys.publicOverlay(token),
          });
          return;
        }
        scheduleReconnect();
      };
    };

    connect();
    return () => {
      closed = true;
      if (retryTimer !== null) window.clearTimeout(retryTimer);
      if (pingTimer !== null) window.clearInterval(pingTimer);
      socket?.close();
    };
  }, [queryClient, token]);
}

export function OverlayView({ token }: { readonly token: string }) {
  const query = usePublicOverlay(token);
  const snapshot = query.data;
  const settings = useOverlaySettings(snapshot?.id ?? '', token);
  useOverlaySocket(token);

  if (query.isPending) {
    return <main className="obs-overlay" aria-label="Live overlay" />;
  }

  if (query.isError) {
    const notFound =
      query.error instanceof ApiError && query.error.status === 404;
    return (
      <main className="obs-overlay" aria-label="Live overlay">
        <div className="obs-status" role="alert">
          <p className="font-pixel text-[10px] tracking-[0.1em] uppercase">
            Overlay unavailable
          </p>
          <p className="mt-3 text-[14px] leading-relaxed font-semibold">
            {notFound
              ? 'This overlay is inactive or the browser-source token is invalid. Copy the URL again from Dashboard → Overlays.'
              : 'Could not load this overlay from the API. Check your connection and reload the browser source.'}
          </p>
        </div>
      </main>
    );
  }

  if (!snapshot)
    return <main className="obs-overlay" aria-label="Live overlay" />;

  if (!snapshot.is_active) {
    return (
      <main className="obs-overlay" aria-label="Live overlay">
        <div className="obs-status" role="status">
          <p className="font-pixel text-[10px] tracking-[0.1em] uppercase">
            Overlay paused
          </p>
          <p className="mt-3 text-[14px] leading-relaxed font-semibold">
            This overlay is inactive. Activate it in Dashboard → Overlays to let
            live events play again.
          </p>
        </div>
      </main>
    );
  }

  const character = toCharacter(snapshot.character);
  const animations = snapshot.animations.map(toAnimation);

  return (
    <main className="obs-overlay" aria-label="Live overlay">
      <OverlayLiveView
        overlayId={snapshot.id}
        character={character}
        animations={animations}
        settings={settings}
      />
    </main>
  );
}
