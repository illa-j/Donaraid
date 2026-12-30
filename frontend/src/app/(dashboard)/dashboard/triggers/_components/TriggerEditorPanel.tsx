'use client';

import { memo, type RefObject } from 'react';
import type { Character, LiveTrigger } from '../../../_lib/types';
import { TriggerForm } from './TriggerForm';

function TriggerEditorPanelInner({
  formRef,
  editingTrigger,
  characters,
  formVersion,
  onSaved,
  onCancel,
}: {
  readonly formRef: RefObject<HTMLDivElement | null>;
  readonly editingTrigger: LiveTrigger | null;
  readonly characters: readonly Character[];
  readonly formVersion: number;
  readonly onSaved: (message: string) => void;
  readonly onCancel: () => void;
}) {
  return (
    <div ref={formRef} className="min-w-0 scroll-mt-24">
      {editingTrigger ? (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-2 border-ink bg-coin px-3 py-2 shadow-[3px_3px_0_#0b1324]">
          <p className="text-[13px] font-extrabold text-ink">
            Editing “{editingTrigger.event_name}”
          </p>
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={onCancel}
          >
            Cancel edit
          </button>
        </div>
      ) : null}
      <TriggerForm
        key={
          editingTrigger
            ? `edit-${editingTrigger.id}-${formVersion}`
            : `new-${formVersion}`
        }
        trigger={editingTrigger}
        defaultCharacterId={characters[0]?.id ?? ''}
        onSaved={onSaved}
        onCancel={onCancel}
      />
    </div>
  );
}

export const TriggerEditorPanel = memo(TriggerEditorPanelInner);
