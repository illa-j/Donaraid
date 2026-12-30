'use client';

import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useDeleteOverlayMutation,
  useRotateOverlayTokenMutation,
  useUpdateOverlayMutation,
} from '../../../../_lib/api/mutations';
import type { Overlay } from '../../../../_lib/types';

export interface OverlayCardMessage {
  readonly tone: 'ok' | 'error';
  readonly text: string;
}

export function useOverlayCardActions(overlayId: string) {
  const updateOverlay = useUpdateOverlayMutation();
  const rotateToken = useRotateOverlayTokenMutation();
  const deleteOverlay = useDeleteOverlayMutation();
  const [message, setMessage] = useState<OverlayCardMessage | null>(null);

  const pending =
    updateOverlay.isPending || rotateToken.isPending || deleteOverlay.isPending;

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

  const toggleActive = async (overlay: Overlay, inLiveSession: boolean) => {
    setMessage(null);
    if (overlay.is_active && inLiveSession) {
      setMessage({
        tone: 'error',
        text: 'End the active live session before changing its overlay.',
      });
      return;
    }
    await runAction(
      () =>
        updateOverlay.mutateAsync({
          id: overlay.id,
          patch: { is_active: !overlay.is_active },
        }),
      overlay.is_active ? 'Overlay deactivated.' : 'Overlay activated.',
    );
  };

  const rotate = () =>
    runAction(
      () => rotateToken.mutateAsync(overlayId),
      'Token rotated. Update the URL in OBS.',
    );

  const remove = () =>
    runAction(() => deleteOverlay.mutateAsync(overlayId), 'Overlay deleted.');

  return { message, pending, copyUrl, toggleActive, rotate, remove };
}
