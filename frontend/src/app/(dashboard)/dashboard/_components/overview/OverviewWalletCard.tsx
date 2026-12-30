'use client';

import Link from 'next/link';
import {
  formatDate,
  formatNumber,
  formatSignedCredits,
} from '../../../_lib/format';
import { useTransactions, useWallet } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

export function OverviewWalletCard() {
  const wallet = useWallet();
  const transactions = useTransactions();
  const recentTransactions = transactions.slice(0, 4);
  return (
    <section className="dash-card overflow-hidden">
      <div className="on-dark border-b-2 border-ink bg-ink p-5 text-white">
        <p className="font-pixel text-[8px] tracking-[0.1em] text-mint uppercase">
          Wallet
        </p>
        <p className="mt-3 text-[36px] leading-none font-extrabold">
          {formatNumber(wallet.balance)}{' '}
          <span className="text-[15px] font-bold text-white/60">credits</span>
        </p>
        <p className="mt-2 text-[12px] font-medium text-white/55">
          Top up with Telegram Stars · 1 credit = 1 Star
        </p>
      </div>
      <div className="p-5">
        {recentTransactions.length === 0 ? (
          <p className="text-[13px] text-ink/60">No transactions yet.</p>
        ) : (
          <ul className="flex list-none flex-col gap-3">
            {recentTransactions.map((transaction) => (
              <li
                key={transaction.id}
                className="flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <p className="truncate text-[13px] font-bold text-ink">
                    {transaction.description ?? transaction.type}
                  </p>
                  <p className="mt-0.5 text-[11px] font-medium text-ink/65">
                    {formatDate(transaction.created_at)}
                  </p>
                </div>
                <span
                  className={
                    transaction.amount >= 0
                      ? 'flex-none text-[13px] font-extrabold text-[#047857]'
                      : 'flex-none text-[13px] font-extrabold text-[#be123c]'
                  }
                >
                  {formatSignedCredits(transaction.amount)}
                </span>
              </li>
            ))}
          </ul>
        )}
        <Link
          href="/dashboard/wallet"
          className="dash-btn dash-btn--mint mt-5 w-full"
        >
          <DashIcon name="coin" size={15} />
          Top up credits
        </Link>
      </div>
    </section>
  );
}
