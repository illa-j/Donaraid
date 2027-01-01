'use client';

import Link from 'next/link';
import { formatNumber } from '../../../../_lib/format';
import { DashIcon } from '../../../../_components/DashIcon';

export function NewCharacterFormFooter({
  error,
  selectedProviderLabel,
  cost,
  canAfford,
  busy,
}: {
  readonly error: string | null;
  readonly selectedProviderLabel: string;
  readonly cost: number;
  readonly canAfford: boolean;
  readonly busy: boolean;
}) {
  return (
    <>
      {error ? (
        <p
          role="alert"
          className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2.5 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}{' '}
          {error.toLowerCase().includes('not enough credits') ? (
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          ) : null}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-5">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Generation cost
          </p>
          <p className="mt-1 text-[15px] font-extrabold text-ink">
            {selectedProviderLabel} · {formatNumber(cost)} credits
          </p>
          <p className="mt-1 text-[12px] font-semibold text-ink/65">
            Credits are charged when the job starts.
          </p>
        </div>
        <button
          type="submit"
          className="dash-btn dash-btn--primary"
          disabled={busy || !canAfford}
        >
          <DashIcon name="spark" size={16} />
          {busy ? 'Starting…' : 'Generate character'}
        </button>
      </div>
    </>
  );
}
