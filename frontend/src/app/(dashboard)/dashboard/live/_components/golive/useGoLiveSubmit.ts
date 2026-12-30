'use client';

import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useStartStreamSessionMutation } from '../../../../_lib/api/mutations';
import { PLATFORM_LABELS } from '../../../../_lib/live';
import type { GoLiveFormValues } from '../../../../_lib/schemas';
import type { Character, LiveChannel, Overlay } from '../../../../_lib/types';

export function useGoLiveSubmit({
  channel,
  overlay,
  overlayCharacter,
  onNotice,
}: {
  readonly channel: LiveChannel | undefined;
  readonly overlay: Overlay | undefined;
  readonly overlayCharacter: Character | undefined;
  readonly onNotice: (message: string) => void;
}) {
  const startStreamSession = useStartStreamSessionMutation();
  const [serverError, setServerError] = useState<string | null>(null);

  const onSubmit = async (values: GoLiveFormValues) => {
    setServerError(null);
    if (!channel) {
      setServerError('Connect and activate a channel before going live.');
      return;
    }
    if (!overlay) {
      setServerError('Create and activate an overlay before going live.');
      return;
    }
    try {
      await startStreamSession.mutateAsync({
        channel_id: channel.id,
        overlay_id: overlay.id,
        character_id: overlay.character_id,
        platform: channel.platform,
        title: values.title,
      });
      onNotice(
        `You are live on ${PLATFORM_LABELS[channel.platform]} as ${overlayCharacter?.name ?? 'your character'}.`,
      );
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return {
    serverError,
    setServerError,
    isPending: startStreamSession.isPending,
    onSubmit,
  };
}
