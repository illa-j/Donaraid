'use client';

import { useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef } from 'react';
import { queryKeys } from '@/app/(dashboard)/_lib/api/queries';
import {
  overlayActionDtoSchema,
  publicOverlayDtoSchema,
} from '@/app/(dashboard)/_lib/api/schemas';
import type { OverlayAction } from '@/app/(dashboard)/_lib/types';

export interface OverlaySocketHandlers {
  readonly onAction?: (action: OverlayAction) => void;
  readonly onError?: (code: string) => void;
}

export function resolveOverlaySocketUrl(token: string): string {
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

/**
 * Public overlay WebSocket protocol v1:
 * - server sends `snapshot` (protocol_version: 1) and one `action` at a time;
 * - client plays the action, then sends `{ type: "ack", action_id }`;
 * - `ping`/`pong` keepalive and `error` (`invalid_action_id`) are handled;
 * - reconnect uses exponential backoff, except for rejected tokens (1008).
 */
export function useOverlaySocket(
  token: string,
  handlers: OverlaySocketHandlers = {},
) {
  const queryClient = useQueryClient();
  const socketRef = useRef<WebSocket | null>(null);
  const handlersRef = useRef(handlers);

  useEffect(() => {
    handlersRef.current = handlers;
  }, [handlers]);

  const acknowledge = useCallback((actionId: string) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    socket.send(JSON.stringify({ type: 'ack', action_id: actionId }));
  }, []);

  useEffect(() => {
    if (typeof WebSocket === 'undefined') return;
    let closed = false;
    let socket: WebSocket | null = null;
    let retryCount = 0;
    let retryTimer: number | null = null;
    let pingTimer: number | null = null;

    const clearPing = () => {
      if (pingTimer !== null) {
        window.clearInterval(pingTimer);
        pingTimer = null;
      }
    };

    const scheduleReconnect = () => {
      if (closed) return;
      const delay = Math.min(15000, 1000 * 2 ** retryCount);
      retryCount += 1;
      retryTimer = window.setTimeout(connect, delay);
    };

    const connect = () => {
      if (closed) return;
      try {
        socket = new WebSocket(resolveOverlaySocketUrl(token));
      } catch {
        scheduleReconnect();
        return;
      }
      socketRef.current = socket;
      socket.onopen = () => {
        retryCount = 0;
        clearPing();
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
        const record = data as Record<string, unknown>;
        if (record.type === 'snapshot') {
          if (record.protocol_version !== 1) return;
          const parsed = publicOverlayDtoSchema.safeParse(record.overlay);
          if (parsed.success) {
            queryClient.setQueryData(
              queryKeys.publicOverlay(token),
              parsed.data,
            );
          }
          return;
        }
        if (record.type === 'action') {
          const parsed = overlayActionDtoSchema.safeParse(record.action);
          if (parsed.success) handlersRef.current.onAction?.(parsed.data);
          return;
        }
        if (record.type === 'pong') return;
        if (record.type === 'error') {
          if (typeof record.code === 'string') {
            handlersRef.current.onError?.(record.code);
          }
        }
      };
      socket.onerror = () => {
        socket?.close();
      };
      socket.onclose = (event) => {
        clearPing();
        if (socketRef.current === socket) socketRef.current = null;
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
      clearPing();
      if (socketRef.current === socket) socketRef.current = null;
      socket?.close();
    };
  }, [queryClient, token]);

  return { acknowledge };
}
