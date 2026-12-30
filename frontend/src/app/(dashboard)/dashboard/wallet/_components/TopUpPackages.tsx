'use client';

import { CREDIT_PACKAGES } from '../../../_lib/config';
import { formatNumber } from '../../../_lib/format';
import { DashIcon } from '../../../_components/DashIcon';

export function TopUpPackages({
  onTopUp,
}: {
  readonly onTopUp: (credits: number) => void;
}) {
  return (
    <section className="mt-6">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="text-[18px] font-extrabold text-ink">
            Top up with Telegram Stars
          </h2>
          <p className="mt-1 text-[13px] text-ink/60">
            1 credit = 1 Star. Pay with Telegram Stars or without linking
            Telegram to your account.
          </p>
        </div>
      </div>
      <ul className="grid list-none gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {CREDIT_PACKAGES.map((pack) => (
          <li key={pack.credits} className="dash-card flex flex-col p-4">
            <p className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
              {pack.label}
            </p>
            <p className="mt-3 text-[28px] leading-none font-extrabold text-ink">
              {formatNumber(pack.credits)}{' '}
              <span className="text-[13px] font-bold text-ink/65">credits</span>
            </p>
            <p className="mt-2 text-[13px] font-semibold text-ink/60">
              {formatNumber(pack.stars)} Telegram Stars
            </p>
            <button
              type="button"
              className="dash-btn dash-btn--mint mt-4 w-full"
              onClick={() => onTopUp(pack.credits)}
            >
              <DashIcon name="coin" size={15} />
              Top up {formatNumber(pack.credits)}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
