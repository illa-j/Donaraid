'use client';

import {
  formatDate,
  formatNumber,
  formatSignedCredits,
} from '../../../_lib/format';
import { useTransactions } from '../../../_lib/selectors';
import { EmptyState } from '../../../_components/EmptyState';
import { TransactionTypeBadge } from '../../../_components/StatusBadge';

export function TransactionsLedger() {
  const transactions = useTransactions();
  return (
    <section className="dash-card min-w-0 overflow-hidden">
      <div className="border-b-2 border-ink p-5">
        <h2 className="text-[18px] font-extrabold text-ink">Transactions</h2>
        <p className="mt-1 text-[13px] text-ink/60">
          Every credit movement, newest first.
        </p>
      </div>
      {transactions.length === 0 ? (
        <div className="p-5">
          <EmptyState
            icon="coin"
            title="No transactions yet"
            description="Top up credits or start a generation to see ledger entries here."
          />
        </div>
      ) : (
        <>
          <ul
            aria-label="Transaction ledger"
            className="divide-y-2 divide-ink/10 md:hidden"
          >
            {transactions.map((transaction) => (
              <li key={transaction.id} className="p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <TransactionTypeBadge type={transaction.type} />
                  <span
                    className={
                      transaction.amount >= 0
                        ? 'font-extrabold whitespace-nowrap text-[#047857]'
                        : 'font-extrabold whitespace-nowrap text-[#be123c]'
                    }
                  >
                    {formatSignedCredits(transaction.amount)}
                  </span>
                </div>
                <p className="mt-2 text-[13px] font-semibold break-words text-ink">
                  {transaction.description ??
                    transaction.type.replace('_', ' ')}
                </p>
                <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[12px] font-semibold text-ink/65">
                  <span>{formatDate(transaction.created_at)}</span>
                  <span aria-hidden="true">·</span>
                  <span>
                    Balance after {formatNumber(transaction.balance_after)}
                  </span>
                </p>
              </li>
            ))}
          </ul>
          <div
            role="region"
            aria-label="Transaction ledger table"
            tabIndex={0}
            className="hidden overflow-x-auto md:block"
          >
            <table className="dash-table min-w-[640px]">
              <thead>
                <tr>
                  <th scope="col">Type</th>
                  <th scope="col">Description</th>
                  <th scope="col">Amount</th>
                  <th scope="col">Balance after</th>
                  <th scope="col">Date</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td>
                      <TransactionTypeBadge type={transaction.type} />
                    </td>
                    <td className="max-w-[240px] font-semibold text-ink">
                      {transaction.description ??
                        transaction.type.replace('_', ' ')}
                    </td>
                    <td
                      className={
                        transaction.amount >= 0
                          ? 'font-extrabold whitespace-nowrap text-[#047857]'
                          : 'font-extrabold whitespace-nowrap text-[#be123c]'
                      }
                    >
                      {formatSignedCredits(transaction.amount)}
                    </td>
                    <td className="font-bold whitespace-nowrap text-ink/70">
                      {formatNumber(transaction.balance_after)}
                    </td>
                    <td className="text-[12px] font-semibold whitespace-nowrap text-ink/65">
                      {formatDate(transaction.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
