'use client';

import Link from 'next/link';
import { PLATFORM_LABELS } from '../../../../_lib/live';
import type { Character, LiveChannel, Overlay } from '../../../../_lib/types';

export function GoLiveSummaryCard({
  channel,
  overlay,
  character,
  triggerCount,
}: {
  readonly channel: LiveChannel | undefined;
  readonly overlay: Overlay | undefined;
  readonly character: Character | undefined;
  readonly triggerCount: number;
}) {
  if (!channel || !overlay) return null;
  return (
    <>
      <dl className="grid gap-3 border-2 border-dashed border-ink/20 bg-mist px-3 py-3 text-[13px] sm:grid-cols-3">
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Platform
          </dt>
          <dd className="mt-1 font-extrabold text-ink">
            {PLATFORM_LABELS[channel.platform]}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Host character
          </dt>
          <dd className="mt-1 font-extrabold text-ink">
            {character?.name ?? 'Unavailable'}
          </dd>
        </div>
        <div>
          <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Enabled triggers
          </dt>
          <dd className="mt-1 font-extrabold text-ink">{triggerCount} ready</dd>
        </div>
      </dl>
      {triggerCount === 0 ? (
        <p className="border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[13px] font-semibold text-[#92400e]">
          No enabled triggers for this character on{' '}
          {PLATFORM_LABELS[channel.platform]} yet — incoming events will be
          logged as ignored until you add one.{' '}
          <Link
            href="/dashboard/triggers"
            className="font-extrabold underline underline-offset-2"
          >
            Add a trigger
          </Link>
        </p>
      ) : null}
    </>
  );
}
