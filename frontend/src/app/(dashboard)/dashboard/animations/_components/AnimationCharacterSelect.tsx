'use client';

import type { UseFormRegisterReturn } from 'react-hook-form';
import type { Character } from '../../../_lib/types';

export function AnimationCharacterSelect({
  characterField,
  characters,
  invalid,
}: {
  readonly characterField: UseFormRegisterReturn<'character_id'>;
  readonly characters: readonly Character[];
  readonly invalid: boolean;
}) {
  return (
    <div>
      <label htmlFor="animation-character" className="dash-label">
        Character
      </label>
      <select
        id="animation-character"
        className="dash-select max-w-[360px]"
        aria-invalid={invalid}
        {...characterField}
      >
        <option value="">Choose a character…</option>
        {characters.map((character) => (
          <option key={character.id} value={character.id}>
            {character.name}
            {character.is_rigged ? '' : ' · not rigged'}
          </option>
        ))}
      </select>
    </div>
  );
}
