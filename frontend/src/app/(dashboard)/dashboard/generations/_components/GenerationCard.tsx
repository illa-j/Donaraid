'use client';

import { memo } from 'react';
import Link from 'next/link';
import { formatDateTime, formatNumber } from '../../../_lib/format';
import {
  isActiveGenerationStatus,
  readCharacterRigResult,
} from '../../../_lib/generations';
import type { Generation } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { GenerationStatusBadge } from '../../../_components/StatusBadge';

function GenerationCardInner({
  generation,
  targetName,
  providerLabel,
  onCancel,
  onRetry,
}: {
  readonly generation: Generation;
  readonly targetName: string | null;
  readonly providerLabel: string | null;
  readonly onCancel: (id: string) => void;
  readonly onRetry: (id: string) => void;
}) {
  const active = isActiveGenerationStatus(generation.status);
  const rig = readCharacterRigResult(generation);
  const displayError = generation.error ?? rig?.error ?? null;
  const progress =
    generation.progress ?? (generation.status === 'completed' ? 100 : null);
  const progressValue = Math.max(0, Math.min(100, progress ?? 0));
  const showProgress = active || progress !== null || Boolean(generation.stage);
  const canOpenCharacter =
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
        {providerLabel ? (
          <span className="dash-badge dash-badge--neutral">
            {providerLabel}
          </span>
        ) : null}
        {generation.clip_name ? (
          <code className="border border-ink/20 bg-mist px-1.5 py-0.5 font-mono text-[11px] font-semibold text-ink/75">
            {generation.clip_name}
          </code>
        ) : null}
        {generation.is_loop !== null && generation.is_loop !== undefined ? (
          <span className="dash-badge dash-badge--neutral">
            {generation.is_loop ? 'Loop' : 'One-shot'}
          </span>
        ) : null}
        <span className="ml-auto text-[12px] font-extrabold text-ink/60">
          −{formatNumber(generation.credits_spent)} credits
        </span>
      </div>
      <p className="mt-3 text-[15px] leading-snug font-extrabold break-words text-ink">
        {generation.prompt || 'Untitled generation'}
      </p>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[12px] font-semibold text-ink/65">
        {generation.type === 'animation' ? (
          <span>Character: {targetName ?? 'deleted'}</span>
        ) : null}
        {generation.duration_seconds !== null ? (
          <span>{generation.duration_seconds}s</span>
        ) : null}
        <span>Created {formatDateTime(generation.created_at)}</span>
        {generation.completed_at ? (
          <span>Finished {formatDateTime(generation.completed_at)}</span>
        ) : null}
      </div>

      {showProgress ? (
        <div className="mt-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[12px] font-semibold text-ink/65">
            <span>
              {generation.stage
                ? `Stage: ${generation.stage.replace(/_/g, ' ')}`
                : active
                  ? 'Working…'
                  : 'Complete'}
            </span>
            <span>{progress !== null ? `${progressValue}%` : '—'}</span>
          </div>
          <div
            role="progressbar"
            aria-label="Generation progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progressValue}
            className="mt-1.5 h-3 w-full overflow-hidden border-2 border-ink bg-white"
          >
            <div
              className="h-full bg-mint transition-[width]"
              style={{ width: `${progressValue}%` }}
            />
          </div>
        </div>
      ) : null}

      {displayError ? (
        <p className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[12px] font-semibold break-words text-[#a3123d]">
          Error: {displayError}
        </p>
      ) : null}

      <div className="mt-4 flex flex-wrap items-center gap-2 border-t-2 border-dashed border-ink/10 pt-4">
        {canOpenCharacter &&
        generation.character_id &&
        generation.type === 'character' ? (
          <Link
            href={`/dashboard/characters/${generation.character_id}`}
            className="dash-btn dash-btn--secondary dash-btn--sm"
          >
            Open character
            <DashIcon name="arrow-right" size={14} />
          </Link>
        ) : null}
        {generation.status === 'completed' &&
        generation.type === 'animation' ? (
          <Link
            href="/dashboard/animations"
            className="dash-btn dash-btn--secondary dash-btn--sm"
          >
            Open animations
            <DashIcon name="arrow-right" size={14} />
          </Link>
        ) : null}
        {active ? (
          <>
            <InlineConfirm
              label="Cancel job"
              confirmLabel="Cancel job"
              className="dash-btn dash-btn--danger"
              onConfirm={() => onCancel(generation.id)}
            />
            <span className="text-[12px] font-medium text-ink/65">
              Credits are refunded automatically unless the job is already
              processing and the worker cannot cancel — during processing a
              refund is not guaranteed.
            </span>
          </>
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
      </div>
    </li>
  );
}

export const GenerationCard = memo(GenerationCardInner);
