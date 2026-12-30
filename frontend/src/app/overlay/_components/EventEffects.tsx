'use client';

import { memo, type CSSProperties } from 'react';
import type { EffectIntensity, EventEffectId } from '../_lib/scene-config';
import { BurstCanvas } from './BurstCanvas';

interface EventEffectsProps {
  readonly effect: EventEffectId;
  readonly accent: string;
  readonly intensity: EffectIntensity;
}

function EventEffectsInner({ effect, accent, intensity }: EventEffectsProps) {
  if (effect === 'none' || effect === 'shake') return null;
  if (effect === 'confetti' || effect === 'hearts' || effect === 'sparks') {
    return <BurstCanvas kind={effect} accent={accent} intensity={intensity} />;
  }
  const accentStyle = { '--fx-accent': accent } as CSSProperties;
  if (effect === 'flash') {
    return (
      <div
        className="obs-burst-layer obs-burst-flash"
        style={accentStyle}
        aria-hidden="true"
      />
    );
  }
  if (effect === 'ring') {
    return (
      <div
        className="obs-burst-layer obs-burst-rings"
        style={accentStyle}
        aria-hidden="true"
      >
        <span />
        <span />
      </div>
    );
  }
  return (
    <div
      className="obs-burst-layer obs-burst-spotlight"
      style={accentStyle}
      aria-hidden="true"
    />
  );
}

export const EventEffects = memo(EventEffectsInner);
