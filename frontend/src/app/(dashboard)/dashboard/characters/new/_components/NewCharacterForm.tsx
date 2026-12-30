'use client';

import { useGenerationOptionsQuery } from '../../../../_lib/selectors';
import { NewCharacterFormBody } from './NewCharacterFormBody';

export function NewCharacterForm() {
  const optionsQuery = useGenerationOptionsQuery();
  if (optionsQuery.isPending) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading generation options…
      </div>
    );
  }
  if (optionsQuery.isError || !optionsQuery.data) {
    return (
      <div
        role="alert"
        className="dash-card border-[#c9184a] p-5 text-[13px] font-semibold text-[#a3123d]"
      >
        Could not load generation options. Retry in a moment.
      </div>
    );
  }
  return <NewCharacterFormBody options={optionsQuery.data} />;
}
