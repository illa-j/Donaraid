'use client';

import { memo } from 'react';
import { useGenerationOptionsQuery } from '../../../../../_lib/selectors';
import type { Character } from '../../../../../_lib/types';
import { AnimationGeneratorInlineFormBody } from './AnimationGeneratorInlineFormBody';

function AnimationGeneratorInlineFormInner({
  character,
}: {
  readonly character: Character;
}) {
  const optionsQuery = useGenerationOptionsQuery();
  if (optionsQuery.isPending) {
    return (
      <p className="mt-5 border-t-2 border-dashed border-ink/10 pt-5 text-[13px] font-semibold text-ink/60">
        Loading animation options…
      </p>
    );
  }
  if (optionsQuery.isError || !optionsQuery.data) {
    return (
      <p
        role="alert"
        className="mt-5 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
      >
        Could not load animation options.
      </p>
    );
  }
  return (
    <AnimationGeneratorInlineFormBody
      character={character}
      options={optionsQuery.data}
    />
  );
}

export const AnimationGeneratorInlineForm = memo(
  AnimationGeneratorInlineFormInner,
);
