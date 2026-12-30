'use client';

import {
  useAnimations,
  useLiveTriggers,
  useOverlayMeta,
  useOverlaySettings,
} from '../../_lib/selectors';
import { usePreviewControls } from './usePreviewControls';

export type { PreviewController } from './usePreviewControls';

export function usePreviewController(overlayId: string) {
  const meta = useOverlayMeta(overlayId);
  const settings = useOverlaySettings(overlayId, meta.token);
  const liveTriggers = useLiveTriggers();
  const animations = useAnimations();

  return usePreviewControls({
    characterId: meta.characterId,
    effects: settings.effects,
    liveTriggers,
    animations,
  });
}
