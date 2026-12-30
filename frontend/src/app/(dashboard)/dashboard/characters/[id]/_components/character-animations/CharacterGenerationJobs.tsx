'use client';

import { memo } from 'react';
import Link from 'next/link';
import type { CharacterGenerationJob } from '../../../../../_lib/types';
import { GenerationStatusBadge } from '../../../../../_components/StatusBadge';

function CharacterGenerationJobsInner({
  jobs,
}: {
  readonly jobs: readonly CharacterGenerationJob[];
}) {
  if (jobs.length === 0) return null;
  return (
    <div className="mt-5 border-t-2 border-dashed border-ink/10 pt-4">
      <div className="flex items-center justify-between gap-2">
        <p className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
          Jobs for this character
        </p>
        <Link
          href="/dashboard/generations"
          className="text-[12px] font-extrabold text-ink underline decoration-2 underline-offset-4"
        >
          View all
        </Link>
      </div>
      <ul className="mt-3 flex list-none flex-col gap-2">
        {jobs.map((job) => (
          <li
            key={job.id}
            className="flex flex-wrap items-center justify-between gap-2 text-[12px]"
          >
            <span className="max-w-[260px] truncate font-semibold text-ink/70">
              {job.prompt}
            </span>
            <GenerationStatusBadge status={job.status} />
          </li>
        ))}
      </ul>
    </div>
  );
}

export const CharacterGenerationJobs = memo(CharacterGenerationJobsInner);
