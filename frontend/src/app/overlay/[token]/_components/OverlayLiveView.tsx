'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type {
  Animation,
  Character,
  OverlayAction,
} from '@/app/(dashboard)/_lib/types';
import type { OverlaySceneCue } from '../../_lib/cue';
import type { OverlaySettings } from '../../_lib/scene-config';
import { OverlayScene } from '../../_components/OverlayScene';
import { useActionPlayback } from '../_lib/useActionPlayback';
import { useOverlaySocket } from '../_lib/useOverlaySocket';
import { usePreviewSequence } from '../_lib/usePreviewSequence';

export function OverlayLiveView({
  token,
  character,
  animations,
  settings,
}: {
  readonly token: string;
  readonly character: Character;
  readonly animations: readonly Animation[];
  readonly settings: OverlaySettings;
}) {
  const actionHandlerRef = useRef<(action: OverlayAction) => void>(() => {});
  const onSocketAction = useCallback((action: OverlayAction) => {
    actionHandlerRef.current(action);
  }, []);
  const { acknowledge } = useOverlaySocket(token, {
    onAction: onSocketAction,
  });
  const [availableClips, setAvailableClips] = useState<readonly string[]>([]);
  const getClipName = useCallback(
    (action: OverlayAction) => {
      if (!action.animation_id) return null;
      const animation = animations.find(
        (item) => item.id === action.animation_id,
      );
      return animation?.clip_name?.trim() || null;
    },
    [animations],
  );
  const { activeAction, receiveAction, handleClipFinished } = useActionPlayback(
    acknowledge,
    { getClipName, availableClips },
  );
  useEffect(() => {
    actionHandlerRef.current = receiveAction;
  }, [receiveAction]);

  const previewCue = usePreviewSequence(animations, settings.effects);
  const actionCue = useMemo<OverlaySceneCue | null>(() => {
    if (!activeAction) return null;
    const animation = activeAction.animation_id
      ? animations.find((item) => item.id === activeAction.animation_id)
      : undefined;
    return {
      id: activeAction.action_id,
      meta: null,
      line: activeAction.line,
      animation,
      // Server actions do not carry event/trigger metadata, so no reaction.
      effect: 'none',
    };
  }, [activeAction, animations]);

  const cue = previewCue ?? actionCue;
  return (
    <OverlayScene
      settings={settings}
      character={character}
      cue={cue}
      onClipFinished={handleClipFinished}
      onClipsChange={setAvailableClips}
    />
  );
}
