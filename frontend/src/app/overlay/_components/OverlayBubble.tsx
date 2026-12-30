'use client';

import type { OverlaySceneCue } from '../_lib/cue';

export function OverlayBubble({ cue }: { readonly cue: OverlaySceneCue }) {
  return (
    <div key={cue.id} className="obs-bubble-wrap" aria-live="polite">
      {cue.line ? (
        <div className="obs-bubble">
          {cue.meta ? <p className="obs-bubble__meta">{cue.meta}</p> : null}
          <p className="obs-bubble__line">{cue.line}</p>
          {cue.animation ? (
            <p className="obs-bubble__animation">
              Plays animation: {cue.animation.name}
            </p>
          ) : null}
        </div>
      ) : (
        <div className="obs-chip">
          {cue.animation
            ? `Plays animation: ${cue.animation.name}`
            : 'Action has no line or animation'}
        </div>
      )}
    </div>
  );
}
