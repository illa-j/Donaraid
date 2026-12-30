'use client';

import Link from 'next/link';
import { memo } from 'react';
import type { Character } from '../../_lib/types';
import { DashIcon } from '../DashIcon';

function EditorHeaderInner({
  overlayToken,
  character,
  summary,
  onClose,
}: {
  readonly overlayToken: string;
  readonly character: Character | undefined;
  readonly summary: string;
  readonly onClose: () => void;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 border-b-2 border-ink bg-ink p-3 text-white sm:p-5">
      <div className="min-w-0">
        <p className="font-pixel text-[8px] tracking-[0.1em] text-mint uppercase">
          Scene editor
        </p>
        <h2 className="mt-1.5 text-[18px] font-extrabold break-words text-white sm:mt-2 sm:text-[20px]">
          {character?.name ?? 'Character'} · overlay scene
        </h2>
        <p className="mt-1 hidden text-[12px] leading-relaxed font-medium text-white/70 sm:block">
          Stored locally in this browser — no backend needed. Changes appear in
          the preview instantly.
        </p>
        <p className="mt-1 text-[11px] font-semibold text-white/65 sm:mt-1.5">
          {summary}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Link
          href={`/overlay/${overlayToken}`}
          target="_blank"
          rel="noreferrer"
          className="dash-btn dash-btn--mint dash-btn--sm"
        >
          <DashIcon name="external" size={14} />
          Open full overlay
        </Link>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          onClick={onClose}
        >
          <DashIcon name="close" size={14} />
          Close editor
        </button>
      </div>
    </div>
  );
}

export const EditorHeader = memo(EditorHeaderInner);
