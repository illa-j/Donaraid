'use client';

import { memo } from 'react';

import Link from 'next/link';
import { formatDateTime, formatNumber } from '../../../_lib/format';
import type { Generation, GenerationStatus } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { GenerationStatusBadge } from '../../../_components/StatusBadge';

const ACTIVE_STATUSES = new Set<GenerationStatus>([
  'pending',
  'queued',
  'processing',
]);

function GenerationCardInner({
  generation,
  targetName,
  onCancel,
  onRetry,
}: {
  readonly generation: Generation;
  readonly targetName: string | null;
  readonly onCancel: (id: string) => void;
  readonly onRetry: (id: string) => void;
}) {
  const active = ACTIVE_STATUSES.has(generation.status);
  const canOpenResult =
    generation.status === 'completed' &&
    Boolean(generation.character_id) &&
    Boolean(targetName);

  return (
    <li className="dash-card p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="dash-badge dash-badge--neutral capitalize">
          {generation.type}
        </span>
        <GenerationStatusBadge status={generation.status} />
        <span className="ml-auto text-[12px] font-extrabold text-ink/60">
          −{formatNumber(generation.credits_spent)} credits
        </span>
      </div>
      <p className="mt-3 text-[15px] leading-snug font-extrabold break-words text-ink">
        {generation.prompt}
      </p>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[12px] font-semibold text-ink/65">
        {generation.type === 'animation' ? (
          <span>Character: {targetName ?? 'deleted'}</span>
        ) : null}
        <span>Created {formatDateTime(generation.created_at)}</span>
        {generation.completed_at ? (
          <span>Finished {formatDateTime(generation.completed_at)}</span>
        ) : null}
        {generation.error ? (
          <span className="text-[#a3123d]">Error: {generation.error}</span>
        ) : null}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2 border-t-2 border-dashed border-ink/10 pt-4">
        {canOpenResult && generation.character_id ? (
          <Link
            href={`/dashboard/characters/${generation.character_id}`}
            className="dash-btn dash-btn--secondary dash-btn--sm"
          >
            Open character
            <DashIcon name="arrow-right" size={14} />
          </Link>
        ) : null}
        {active ? (
          <InlineConfirm
            label="Cancel job"
            confirmLabel="Cancel job"
            className="dash-btn dash-btn--danger"
            onConfirm={() => onCancel(generation.id)}
          />
        ) : (
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={() => onRetry(generation.id)}
          >
            <DashIcon name="retry" size={14} />
            Retry
          </button>
        )}
        {active ? (
          <span className="text-[12px] font-medium text-ink/65">
            Demo job advances automatically — cancelling stops processing.
          </span>
        ) : null}
      </div>
    </li>
  );
}

export const GenerationCard = memo(GenerationCardInner);
