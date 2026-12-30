'use client';

import { useCallback } from 'react';
import {
  applyTheme,
  type AmbientEffectId,
  type OverlayBackgroundSettings,
  type OverlayEffectsSettings,
  type OverlayEventType,
  type OverlayLayoutSettings,
  type OverlayReaction,
  type OverlaySettings,
  type SceneTheme,
} from '@/app/overlay/_lib/scene-config';
import { updateOverlaySettingsWith } from '../../_lib/overlay-settings-store';

export function useOverlayEditorActions(overlayId: string) {
  const updateWith = useCallback(
    (updater: (current: OverlaySettings) => OverlaySettings) => {
      updateOverlaySettingsWith(overlayId, updater);
    },
    [overlayId],
  );
  const updateBackground = useCallback(
    (patch: Partial<OverlayBackgroundSettings>) => {
      updateOverlaySettingsWith(overlayId, (current) => ({
        ...current,
        background: { ...current.background, ...patch },
      }));
    },
    [overlayId],
  );
  const updateEffects = useCallback(
    (patch: Partial<OverlayEffectsSettings>) => {
      updateOverlaySettingsWith(overlayId, (current) => ({
        ...current,
        effects: { ...current.effects, ...patch },
      }));
    },
    [overlayId],
  );
  const updateLayout = useCallback(
    (patch: Partial<OverlayLayoutSettings>) => {
      updateOverlaySettingsWith(overlayId, (current) => ({
        ...current,
        layout: { ...current.layout, ...patch },
      }));
    },
    [overlayId],
  );
  const applyThemePreset = useCallback(
    (theme: SceneTheme) => {
      updateOverlaySettingsWith(overlayId, (current) =>
        applyTheme(current, theme),
      );
    },
    [overlayId],
  );
  const toggleAmbient = useCallback(
    (id: AmbientEffectId) => {
      updateOverlaySettingsWith(overlayId, (current) => {
        const currentAmbient = current.effects.ambient;
        return {
          ...current,
          effects: {
            ...current.effects,
            ambient: currentAmbient.includes(id)
              ? currentAmbient.filter((effect) => effect !== id)
              : [...currentAmbient, id],
          },
        };
      });
    },
    [overlayId],
  );
  const updateEventReaction = useCallback(
    (type: OverlayEventType, reaction: OverlayReaction) => {
      updateOverlaySettingsWith(overlayId, (current) => ({
        ...current,
        effects: {
          ...current.effects,
          eventReactions: {
            ...current.effects.eventReactions,
            [type]: reaction,
          },
        },
      }));
    },
    [overlayId],
  );
  const updateTriggerReaction = useCallback(
    (triggerId: string, reaction: OverlayReaction | null) => {
      updateOverlaySettingsWith(overlayId, (current) => {
        const next = { ...current.effects.triggerReactions };
        if (reaction === null) delete next[triggerId];
        else next[triggerId] = reaction;
        return {
          ...current,
          effects: { ...current.effects, triggerReactions: next },
        };
      });
    },
    [overlayId],
  );
  const updateCustomCss = useCallback(
    (value: string) => {
      updateWith((current) => ({ ...current, customCss: value }));
    },
    [updateWith],
  );

  return {
    updateBackground,
    updateEffects,
    updateLayout,
    applyThemePreset,
    toggleAmbient,
    updateEventReaction,
    updateTriggerReaction,
    updateCustomCss,
  };
}
