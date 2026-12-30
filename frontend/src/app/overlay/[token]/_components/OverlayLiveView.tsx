'use client';

import type { Animation, Character } from '@/app/(dashboard)/_lib/types';
import type { OverlaySettings } from '../../_lib/scene-config';
import { OverlayScene } from '../../_components/OverlayScene';
import { useDemoLiveHighlight } from '../_lib/useDemoLiveHighlight';
import { usePreviewSequence } from '../_lib/usePreviewSequence';

export function OverlayLiveView({
  overlayId,
  character,
  animations,
  settings,
}: {
  readonly overlayId: string;
  readonly character: Character;
  readonly animations: readonly Animation[];
  readonly settings: OverlaySettings;
}) {
  const { session, highlight } = useDemoLiveHighlight(
    overlayId,
    animations,
    settings.effects,
  );
  const preview = usePreviewSequence(animations, settings.effects);
  return (
    <OverlayScene
      settings={settings}
      character={character}
      session={session}
      queued={preview?.event ?? highlight.queuedEvent}
      trigger={preview ? preview.trigger : (highlight.trigger ?? undefined)}
      animation={
        preview ? preview.animation : (highlight.animation ?? undefined)
      }
      eventEffect={preview ? preview.effect : highlight.effect}
    />
  );
}
