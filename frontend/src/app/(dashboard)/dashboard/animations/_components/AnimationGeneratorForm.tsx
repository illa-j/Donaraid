'use client';

import { useGenerationOptionsQuery } from '../../../_lib/selectors';
import { AnimationGeneratorFormBody } from './AnimationGeneratorFormBody';

export function AnimationGeneratorForm() {
  const optionsQuery = useGenerationOptionsQuery();
  if (optionsQuery.isPending) {
    return (
      <p className="mt-4 text-[13px] font-semibold text-ink/60">
        Loading animation options…
      </p>
    );
  }
  if (optionsQuery.isError || !optionsQuery.data) {
    return (
      <p
        role="alert"
        className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
      >
        Could not load animation options. Try again in a moment.
      </p>
    );
  }
  return <AnimationGeneratorFormBody options={optionsQuery.data} />;
}
