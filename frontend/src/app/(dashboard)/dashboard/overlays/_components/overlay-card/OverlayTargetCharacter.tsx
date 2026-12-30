'use client';

import type { Character, Overlay } from '../../../../_lib/types';

export function OverlayTargetCharacter({
  overlay,
  character,
  characters,
  inLiveSession,
}: {
  readonly overlay: Overlay;
  readonly character: Character | undefined;
  readonly characters: readonly Character[];
  readonly inLiveSession: boolean;
}) {
  return (
    <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
      <label htmlFor={`overlay-character-${overlay.id}`} className="dash-label">
        Target character
      </label>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <select
          id={`overlay-character-${overlay.id}`}
          className="dash-select sm:max-w-[320px]"
          value={overlay.character_id}
          disabled
          onChange={() => undefined}
        >
          {!character ? (
            <option value={overlay.character_id}>Character unavailable</option>
          ) : null}
          {characters.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <p className="text-[12px] leading-relaxed font-medium text-ink/60">
          {inLiveSession
            ? 'End the live session to change the target character.'
            : 'Changing the target character is not available in the API yet — create a new overlay for another character.'}
        </p>
      </div>
    </div>
  );
}
