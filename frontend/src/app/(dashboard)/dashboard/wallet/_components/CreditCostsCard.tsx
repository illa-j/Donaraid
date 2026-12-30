'use client';

import type { GENERATION_COSTS } from '../../../_lib/config';
import { formatNumber } from '../../../_lib/format';
import { DashIcon } from '../../../_components/DashIcon';

export function CreditCostsCard({
  costs,
}: {
  readonly costs: typeof GENERATION_COSTS;
}) {
  return (
    <section className="dash-card min-w-0 p-5 sm:p-6">
      <h2 className="text-[18px] font-extrabold text-ink">
        What credits are used for
      </h2>
      <ul className="mt-4 flex list-none flex-col gap-3">
        <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-2 border-ink/15 bg-mist px-3 py-2.5">
          <span className="flex min-w-0 items-center gap-2 text-[14px] font-extrabold text-ink">
            <DashIcon name="characters" size={17} />
            Character generation
          </span>
          <span className="text-[13px] font-extrabold whitespace-nowrap text-ink">
            {formatNumber(costs.character)} credits
          </span>
        </li>
        <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-2 border-ink/15 bg-mist px-3 py-2.5">
          <span className="flex min-w-0 items-center gap-2 text-[14px] font-extrabold text-ink">
            <DashIcon name="animations" size={17} />
            Animation generation
          </span>
          <span className="text-[13px] font-extrabold whitespace-nowrap text-ink">
            {formatNumber(costs.animation)} credits
          </span>
        </li>
        <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-2 border-dashed border-ink/25 px-3 py-2.5">
          <span className="flex min-w-0 items-center gap-2 text-[14px] font-extrabold text-ink/70">
            <DashIcon name="clock" size={17} />
            Live streaming (planned)
          </span>
          <span className="text-[12px] font-semibold whitespace-nowrap text-ink/65">
            placeholder: 5 credits / 10 min
          </span>
        </li>
      </ul>
      <p className="mt-4 text-[12px] leading-relaxed text-ink/65">
        Final generation and streaming prices will be confirmed before launch.
        Every charge and refund appears in the ledger below.
      </p>
    </section>
  );
}
