'use client';

import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useDeleteOverlayMutation,
  useRotateIngestTokenMutation,
  useRotateOverlayTokenMutation,
  useUpdateOverlayMutation,
} from '../../../../_lib/api/mutations';
import type { Overlay } from '../../../../_lib/types';

export interface OverlayCardMessage {
  readonly tone: 'ok' | 'error';
  readonly text: string;
}

export function useOverlayCardActions(
  overlayId: string,
  onIngestToken?: (overlayId: string, token: string) => void,
) {
  const updateOverlay = useUpdateOverlayMutation();
  const rotateToken = useRotateOverlayTokenMutation();
  const rotateIngestToken = useRotateIngestTokenMutation();
  const deleteOverlay = useDeleteOverlayMutation();
  const [message, setMessage] = useState<OverlayCardMessage | null>(null);

  const pending =
    updateOverlay.isPending ||
    rotateToken.isPending ||
    rotateIngestToken.isPending ||
    deleteOverlay.isPending;

  const runAction = async (action: () => Promise<unknown>, okText: string) => {
    setMessage(null);
    try {
      await action();
      setMessage({ tone: 'ok', text: okText });
    } catch (cause) {
      setMessage({ tone: 'error', text: toApiErrorMessage(cause) });
    }
  };

  const copyUrl = async (url: string) => {
    setMessage(null);
    try {
      await navigator.clipboard.writeText(url);
      setMessage({ tone: 'ok', text: 'Browser source URL copied.' });
    } catch {
      setMessage({
        tone: 'error',
        text: 'Could not access the clipboard — select and copy the URL manually.',
      });
    }
  };

  const toggleActive = (overlay: Overlay) =>
    runAction(
      () =>
        updateOverlay.mutateAsync({
          id: overlay.id,
          patch: { is_active: !overlay.is_active },
        }),
      overlay.is_active ? 'Overlay deactivated.' : 'Overlay activated.',
    );

  const changeChannel = (overlay: Overlay, channelId: string) => {
    if (channelId === overlay.channel_id) return Promise.resolve();
    return runAction(
      () =>
        updateOverlay.mutateAsync({
          id: overlay.id,
          patch: { channel_id: channelId },
        }),
      'Overlay channel updated.',
    );
  };

  const rotate = () =>
    runAction(
      () => rotateToken.mutateAsync(overlayId),
      'Token rotated. Update the URL in OBS.',
    );

  const rotateIngest = async () => {
    setMessage(null);
    try {
      const dto = await rotateIngestToken.mutateAsync(overlayId);
      if (dto.ingest_token) onIngestToken?.(overlayId, dto.ingest_token);
      setMessage({
        tone: 'ok',
        text: 'Ingest token rotated. Copy it now — it cannot be shown again.',
      });
    } catch (cause) {
      setMessage({ tone: 'error', text: toApiErrorMessage(cause) });
    }
  };

  const remove = () =>
    runAction(() => deleteOverlay.mutateAsync(overlayId), 'Overlay deleted.');

  return {
    message,
    pending,
    copyUrl,
    toggleActive,
    changeChannel,
    rotate,
    rotateIngest,
    remove,
  };
}
