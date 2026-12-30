'use client';

import { formatNumber } from '../../../_lib/format';
import {
  usePayments,
  useTransactions,
  useWallet,
} from '../../../_lib/selectors';

export function WalletBalanceCard() {
  const wallet = useWallet();
  const payments = usePayments();
  const transactions = useTransactions();
  return (
    <section className="dash-card dash-card--dark on-dark relative min-w-0 overflow-hidden p-5 text-white sm:p-6">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.05)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.05)_1px,transparent_1px)] bg-[size:28px_28px] [mask-image:radial-gradient(ellipse_85%_85%_at_50%_40%,#000,transparent_82%)]"
      />
      <div className="relative z-10">
        <p className="font-pixel text-[8px] tracking-[0.12em] text-mint uppercase">
          Available balance
        </p>
        <p className="mt-4 text-[clamp(2.2rem,6vw,3.4rem)] leading-none font-extrabold break-words">
          {formatNumber(wallet.balance)}{' '}
          <span className="text-[16px] font-bold text-white/55">credits</span>
        </p>
        <p className="mt-4 max-w-[380px] text-[13px] leading-relaxed text-white/65">
          100 credits = 100 Telegram Stars. Generations use credits per job, and
          cancelled jobs return their credits to this balance.
        </p>
        <dl className="mt-6 grid grid-cols-2 gap-3 border-t-2 border-white/10 pt-4 text-[12px]">
          <div>
            <dt className="font-pixel text-[7px] tracking-[0.06em] text-white/65 uppercase">
              Payments
            </dt>
            <dd className="mt-1 text-[16px] font-extrabold">
              {formatNumber(payments.length)}
            </dd>
          </div>
          <div>
            <dt className="font-pixel text-[7px] tracking-[0.06em] text-white/65 uppercase">
              Transactions
            </dt>
            <dd className="mt-1 text-[16px] font-extrabold">
              {formatNumber(transactions.length)}
            </dd>
          </div>
        </dl>
      </div>
    </section>
  );
}
