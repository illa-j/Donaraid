'use client';

import Link from 'next/link';
import { formatNumber } from '../../../_lib/format';
import { useGenerations } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';
import { GenerationStatusBadge } from '../../../_components/StatusBadge';

export function OverviewGenerationsSection() {
  const generations = useGenerations();
  const recentGenerations = generations.slice(0, 4);
  return (
    <section className="dash-card p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Recent generations
          </h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Character and animation jobs running in the studio.
          </p>
        </div>
        <Link
          href="/dashboard/generations"
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          All generations
          <DashIcon name="arrow-right" size={14} />
        </Link>
      </div>
      {recentGenerations.length === 0 ? (
        <EmptyState
          icon="generations"
          title="No generations yet"
          description="Create a character from a photo or animate an existing one — jobs appear here with live status."
        />
      ) : (
        <ul className="flex list-none flex-col divide-y divide-ink/10">
          {recentGenerations.map((generation) => (
            <li
              key={generation.id}
              className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
            >
              <div className="min-w-0">
                <p className="flex flex-wrap items-center gap-2 text-[14px] font-extrabold text-ink">
                  <span className="capitalize">{generation.type}</span>
                  <GenerationStatusBadge status={generation.status} />
                </p>
                <p className="mt-1 max-w-[420px] truncate text-[13px] font-medium text-ink/60">
                  {generation.prompt}
                </p>
              </div>
              <span className="text-[12px] font-bold text-ink/65">
                −{formatNumber(generation.credits_spent)} credits
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
