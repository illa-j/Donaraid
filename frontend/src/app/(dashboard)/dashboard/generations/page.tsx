'use client';

import Link from 'next/link';
import { useCallback, useMemo, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useCancelGenerationMutation,
  useRetryGenerationMutation,
} from '../../_lib/api/mutations';
import { generationProviderLabel } from '../../_lib/generations';
import {
  useCharacters,
  useGenerationOptions,
  useGenerations,
} from '../../_lib/selectors';
import type { GenerationStatus } from '../../_lib/types';
import { DashIcon } from '../../_components/DashIcon';
import { EmptyState } from '../../_components/EmptyState';
import { PageHeader } from '../../_components/PageHeader';
import { GenerationCard } from './_components/GenerationCard';

const FILTERS: readonly { value: 'all' | GenerationStatus; label: string }[] = [
  { value: 'all', label: 'All generations' },
  { value: 'pending', label: 'Pending' },
  { value: 'queued', label: 'Queued' },
  { value: 'processing', label: 'Processing' },
  { value: 'completed', label: 'Completed' },
  { value: 'failed', label: 'Failed' },
  { value: 'cancelled', label: 'Cancelled' },
  { value: 'timed_out', label: 'Timed out' },
];

export default function GenerationsPage() {
  const allGenerations = useGenerations();
  const characters = useCharacters();
  const options = useGenerationOptions();
  const cancelGeneration = useCancelGenerationMutation();
  const retryGeneration = useRetryGenerationMutation();
  const [filter, setFilter] = useState<'all' | GenerationStatus>('all');
  const [message, setMessage] = useState<{
    tone: 'ok' | 'error';
    text: string;
  } | null>(null);
  const generations = useMemo(
    () =>
      [...allGenerations]
        .filter((item) => (filter === 'all' ? true : item.status === filter))
        .sort((a, b) => b.created_at.localeCompare(a.created_at)),
    [filter, allGenerations],
  );
  const characterName = (id: string | null) =>
    characters.find((character) => character.id === id)?.name ?? null;

  const handleCancel = useCallback(
    (id: string) => {
      setMessage(null);
      void cancelGeneration
        .mutateAsync(id)
        .then(() => setMessage({ tone: 'ok', text: 'Generation cancelled.' }))
        .catch((cause: unknown) =>
          setMessage({ tone: 'error', text: toApiErrorMessage(cause) }),
        );
    },
    [cancelGeneration],
  );

  const handleRetry = useCallback(
    (id: string) => {
      setMessage(null);
      void retryGeneration
        .mutateAsync(id)
        .then(() =>
          setMessage({
            tone: 'ok',
            text: 'New generation started — the copy is at the top of the list.',
          }),
        )
        .catch((cause: unknown) =>
          setMessage({ tone: 'error', text: toApiErrorMessage(cause) }),
        );
    },
    [retryGeneration],
  );

  return (
    <div>
      <PageHeader
        eyebrow="Studio jobs"
        title="Generations"
        description="Character and animation jobs created from photos and prompts. Active jobs update automatically with progress and stage."
        actions={
          <>
            <Link
              href="/dashboard/characters/new"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="plus" size={15} />
              New character
            </Link>
            <Link
              href="/dashboard/animations"
              className="dash-btn dash-btn--secondary"
            >
              <DashIcon name="animations" size={15} />
              Generate animation
            </Link>
          </>
        }
      />
      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={
            message.tone === 'error'
              ? 'mb-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2.5 text-[13px] font-semibold text-[#a3123d]'
              : 'mb-4 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2.5 text-[13px] font-semibold text-[#075985]'
          }
        >
          {message.text}
        </p>
      ) : null}
      <div className="dash-card mb-5 flex flex-wrap items-end justify-between gap-3 p-4">
        <div className="w-full sm:w-[230px]">
          <label htmlFor="generation-filter" className="dash-label">
            Status
          </label>
          <select
            id="generation-filter"
            className="dash-select"
            value={filter}
            onChange={(event) =>
              setFilter(event.target.value as 'all' | GenerationStatus)
            }
          >
            {FILTERS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </div>
        <p className="pb-2 text-[12px] font-bold text-ink/65">
          {generations.length} of {allGenerations.length} jobs
        </p>
      </div>
      {allGenerations.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="generations"
            title="No generations yet"
            description="Start with a photo and a prompt to generate your first character, or animate an existing character."
            action={
              <Link
                href="/dashboard/characters/new"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="plus" size={15} />
                Generate a character
              </Link>
            }
          />
        </div>
      ) : generations.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="generations"
            title="No jobs with that status"
            description="Try another filter to see the rest of your generation history."
            action={
              <button
                type="button"
                className="dash-btn dash-btn--secondary"
                onClick={() => setFilter('all')}
              >
                Show all generations
              </button>
            }
          />
        </div>
      ) : (
        <ul className="flex list-none flex-col gap-4">
          {generations.map((generation) => (
            <GenerationCard
              key={generation.id}
              generation={generation}
              targetName={characterName(generation.character_id)}
              providerLabel={generationProviderLabel(
                generation.provider,
                options,
              )}
              onCancel={handleCancel}
              onRetry={handleRetry}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
