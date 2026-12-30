'use client';

import type {
  AmbientEffectId,
  OverlayBackgroundSettings,
  OverlayEffectsSettings,
  OverlayEventType,
  OverlayLayoutSettings,
  OverlayReaction,
  SceneTheme,
} from '@/app/overlay/_lib/scene-config';
import type { Character, LiveTrigger } from '../../_lib/types';
import { AdvancedSection } from './AdvancedSection';
import { AmbientEffectsSection } from './AmbientEffectsSection';
import { BackgroundSection } from './BackgroundSection';
import { EventReactionsSection } from './EventReactionsSection';
import { LayoutSection } from './LayoutSection';
import { PreviewAnimationSection } from './PreviewAnimationSection';
import { PreviewEventsSection } from './PreviewEventsSection';
import { StartHereGuide } from './StartHereGuide';
import { ThemesSection } from './ThemesSection';
import type { PreviewController } from './usePreviewController';

export interface OverlayEditorActions {
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
  readonly updateEffects: (patch: Partial<OverlayEffectsSettings>) => void;
  readonly updateLayout: (patch: Partial<OverlayLayoutSettings>) => void;
  readonly applyThemePreset: (theme: SceneTheme) => void;
  readonly toggleAmbient: (id: AmbientEffectId) => void;
  readonly updateEventReaction: (
    type: OverlayEventType,
    reaction: OverlayReaction,
  ) => void;
  readonly updateTriggerReaction: (
    triggerId: string,
    reaction: OverlayReaction | null,
  ) => void;
  readonly updateCustomCss: (value: string) => void;
}

export function OverlayEditorControls({
  overlayId,
  overlayToken,
  character,
  preview,
  background,
  effects,
  layout,
  customCss,
  characterTriggers,
  customTriggerCount,
  actions,
}: {
  readonly overlayId: string;
  readonly overlayToken: string;
  readonly character: Character | undefined;
  readonly preview: PreviewController;
  readonly background: OverlayBackgroundSettings;
  readonly effects: OverlayEffectsSettings;
  readonly layout: OverlayLayoutSettings;
  readonly customCss: string;
  readonly characterTriggers: readonly LiveTrigger[];
  readonly customTriggerCount: number;
  readonly actions: OverlayEditorActions;
}) {
  return (
    <div className="overlay-editor-controls order-2 flex min-w-0 flex-1 flex-col gap-7 p-4 sm:p-5 md:order-1 xl:p-6">
      <StartHereGuide />
      <PreviewEventsSection
        overlayId={overlayId}
        character={character}
        preview={preview}
      />
      <PreviewAnimationSection overlayId={overlayId} preview={preview} />
      <ThemesSection onApplyTheme={actions.applyThemePreset} />
      <BackgroundSection
        overlayId={overlayId}
        background={background}
        updateBackground={actions.updateBackground}
      />
      <AmbientEffectsSection
        ambient={effects.ambient}
        intensity={effects.intensity}
        accent={effects.accent}
        updateEffects={actions.updateEffects}
        toggleAmbient={actions.toggleAmbient}
      />
      <EventReactionsSection
        eventReactions={effects.eventReactions}
        triggerReactions={effects.triggerReactions}
        updateEventReaction={actions.updateEventReaction}
        updateTriggerReaction={actions.updateTriggerReaction}
        characterTriggers={characterTriggers}
        customTriggerCount={customTriggerCount}
      />
      <LayoutSection layout={layout} updateLayout={actions.updateLayout} />
      <AdvancedSection
        overlayId={overlayId}
        overlayToken={overlayToken}
        customCss={customCss}
        onCustomCssChange={actions.updateCustomCss}
      />
    </div>
  );
}
