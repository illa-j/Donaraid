'use client';

import Link from 'next/link';
import type { CSSProperties } from 'react';
import { describeOverlaySettings } from '@/app/overlay/_lib/scene-config';
import { formatDate } from '../../../../_lib/format';
import type { Character, Overlay } from '../../../../_lib/types';
import { DashIcon } from '../../../../_components/DashIcon';
import { InlineConfirm } from '../../../../_components/InlineConfirm';

export function OverlayCardHeader({
  overlay,
  character,
  inLiveSession,
  pending,
  sceneSwatchStyle,
  onEdit,
  onToggle,
  onRotate,
  onDelete,
}: {
  readonly overlay: Overlay;
  readonly character: Character | undefined;
  readonly inLiveSession: boolean;
  readonly pending: boolean;
  readonly sceneSwatchStyle: CSSProperties;
  readonly onEdit: () => void;
  readonly onToggle: () => void;
  readonly onRotate: () => void;
  readonly onDelete: () => void;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={
              overlay.is_active
                ? 'dash-badge dash-badge--success'
                : 'dash-badge dash-badge--neutral'
            }
          >
            {overlay.is_active ? 'Active' : 'Inactive'}
          </span>
          {inLiveSession ? (
            <span className="dash-badge dash-badge--danger">On air</span>
          ) : null}
        </div>
        <h3 className="mt-2 text-[17px] font-extrabold text-ink">
          {character ? (
            <Link
              href={`/dashboard/characters/${character.id}`}
              className="underline-offset-4 hover:underline"
            >
              {character.name}
            </Link>
          ) : (
            'Character unavailable'
          )}{' '}
          <span className="text-[13px] font-bold text-ink/65">
            · OBS overlay
          </span>
        </h3>
        <p className="mt-1 flex flex-wrap items-center gap-2 text-[11px] font-medium text-ink/65">
          <span
            aria-hidden="true"
            className="inline-block h-3.5 w-3.5 flex-none border border-ink"
            style={sceneSwatchStyle}
          />
          <span>
            {describeOverlaySettings(overlay.settings)} · Created{' '}
            {formatDate(overlay.created_at)}
          </span>
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          onClick={onEdit}
        >
          <DashIcon name="spark" size={14} />
          Customize
        </button>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          disabled={pending}
          onClick={onToggle}
        >
          {overlay.is_active ? 'Deactivate' : 'Activate'}
        </button>
        <InlineConfirm
          label="Rotate token"
          confirmLabel="Rotate token"
          disabled={pending || inLiveSession}
          onConfirm={onRotate}
        />
        <InlineConfirm
          label="Delete"
          confirmLabel="Delete overlay"
          disabled={pending || inLiveSession}
          onConfirm={onDelete}
        />
      </div>
    </div>
  );
}
