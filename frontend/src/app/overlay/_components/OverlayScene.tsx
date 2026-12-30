'use client';

import { memo, type CSSProperties } from 'react';
import type { Character } from '../../(dashboard)/_lib/types';
import { resolveAnimationClip } from '../_lib/animation-clips';
import type { OverlaySceneCue } from '../_lib/cue';
import type { OverlaySettings } from '../_lib/scene-config';
import { AmbientEffects } from './AmbientEffects';
import { EventEffects } from './EventEffects';
import { OverlayBackgroundLayer } from './OverlayBackgroundLayer';
import { OverlayBubble } from './OverlayBubble';
import { OverlayCharacter } from './OverlayCharacter';
import { OverlayIdleChip } from './OverlayIdleChip';
import { withAlpha } from './fx-utils';
import { useOverlaySceneEffects } from './useOverlaySceneEffects';

interface OverlaySceneProps {
  readonly settings: OverlaySettings;
  readonly character: Character;
  readonly cue: OverlaySceneCue | null;
  readonly onClipFinished?: (clip: string) => void;
  readonly onClipsChange?: (clips: readonly string[]) => void;
}

function OverlaySceneInner({
  settings,
  character,
  cue,
  onClipFinished,
  onClipsChange,
}: OverlaySceneProps) {
  const { background, layout, effects } = settings;
  const accent = effects.accent;
  const queuedId = cue?.id ?? null;
  const queuedClip = resolveAnimationClip(cue?.animation ?? null);
  const eventEffect = cue?.effect ?? 'none';
  const { sceneRef, worldRef, characterRef } = useOverlaySceneEffects(
    queuedId,
    queuedClip,
    eventEffect,
  );
  const sceneStyle = {
    '--obs-accent': accent,
    '--obs-accent-soft': withAlpha(accent, 0.32),
    '--obs-accent-faint': withAlpha(accent, 0.14),
    '--obs-accent-glow': withAlpha(accent, 0.55),
    '--fx-opacity':
      effects.intensity === 'low'
        ? 0.6
        : effects.intensity === 'high'
          ? 1
          : 0.85,
    '--char-scale': layout.characterScale,
    '--char-x': layout.characterX,
    '--char-y': layout.characterY,
    '--bubble-scale': layout.bubbleScale,
    '--bg-blur': background.blur,
  } as CSSProperties;

  const bubbleNode = cue ? <OverlayBubble cue={cue} /> : null;

  return (
    <div
      ref={sceneRef}
      className="obs-scene"
      style={sceneStyle}
      data-intensity={effects.intensity}
    >
      <style>{settings.customCss}</style>
      <OverlayBackgroundLayer background={background} />
      <AmbientEffects
        effects={effects.ambient}
        intensity={effects.intensity}
        accent={accent}
      />
      <div ref={worldRef} className="obs-world">
        {cue && layout.showBubble && layout.bubblePosition === 'above'
          ? bubbleNode
          : null}
        {layout.showCharacter ? (
          <div className="obs-character-slot">
            <OverlayCharacter
              character={character}
              controllerRef={characterRef}
              onClipFinished={onClipFinished}
              onClipsChange={onClipsChange}
            />
          </div>
        ) : null}
        {cue && layout.showBubble && layout.bubblePosition === 'below'
          ? bubbleNode
          : null}
      </div>
      {cue && eventEffect !== 'none' ? (
        <EventEffects
          key={cue.id}
          effect={eventEffect}
          accent={accent}
          intensity={effects.intensity}
        />
      ) : null}
      {!cue ? <OverlayIdleChip /> : null}
    </div>
  );
}

export const OverlayScene = memo(OverlaySceneInner);
