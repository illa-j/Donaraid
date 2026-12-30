'use client';

import { useMemo } from 'react';
import {
  useCharacterById,
  useLiveTriggers,
  useOverlayBackground,
  useOverlayCustomCss,
  useOverlayEffects,
  useOverlayLayout,
  useOverlayMeta,
  useOverlaySummary,
} from '../_lib/selectors';
import { EditorHeader } from './overlay-editor/EditorHeader';
import { EditorPreviewAside } from './overlay-editor/EditorPreviewAside';
import { OverlayEditorControls } from './overlay-editor/OverlayEditorControls';
import { useOverlayEditorActions } from './overlay-editor/useOverlayEditorActions';
import { usePreviewController } from './overlay-editor/usePreviewController';

export function OverlaySceneEditor({
  overlayId,
  onClose,
}: {
  readonly overlayId: string;
  readonly onClose: () => void;
}) {
  const meta = useOverlayMeta(overlayId);
  const character = useCharacterById(meta.characterId);
  const background = useOverlayBackground(overlayId, meta.token);
  const effects = useOverlayEffects(overlayId, meta.token);
  const layout = useOverlayLayout(overlayId, meta.token);
  const customCss = useOverlayCustomCss(overlayId, meta.token);
  const summary = useOverlaySummary(overlayId, meta.token);
  const liveTriggers = useLiveTriggers();
  const preview = usePreviewController(overlayId);
  const actions = useOverlayEditorActions(overlayId);

  const characterTriggers = useMemo(
    () =>
      [...liveTriggers]
        .filter((trigger) => trigger.character_id === meta.characterId)
        .sort(
          (a, b) =>
            b.priority - a.priority ||
            a.created_at.localeCompare(b.created_at) ||
            a.event_name.localeCompare(b.event_name),
        ),
    [liveTriggers, meta.characterId],
  );

  if (!meta.exists || !background || !effects || !layout) return null;
  const customTriggerCount = characterTriggers.filter(
    (trigger) => effects.triggerReactions[trigger.id],
  ).length;

  return (
    <section className="dash-card">
      <h1 className="sr-only">
        Overlay scene editor — {character?.name ?? 'Character'}
      </h1>
      <EditorHeader
        overlayToken={meta.token}
        character={character}
        summary={summary}
        onClose={onClose}
      />
      <div className="flex flex-col md:flex-row md:items-start">
        <EditorPreviewAside
          overlayToken={meta.token}
          aspect={preview.aspect}
          setAspect={preview.setAspect}
          previewCollapsed={preview.previewCollapsed}
          setPreviewCollapsed={preview.setPreviewCollapsed}
          frameClass={preview.frameClass}
          previewFrameRef={preview.previewFrameRef}
        />
        <OverlayEditorControls
          overlayId={overlayId}
          overlayToken={meta.token}
          character={character}
          preview={preview}
          background={background}
          effects={effects}
          layout={layout}
          customCss={customCss}
          characterTriggers={characterTriggers}
          customTriggerCount={customTriggerCount}
          actions={actions}
        />
      </div>
    </section>
  );
}
