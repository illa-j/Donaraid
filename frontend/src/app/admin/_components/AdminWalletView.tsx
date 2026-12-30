'use client';

import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { formatDate, formatSignedCredits } from '@/app/(dashboard)/_lib/format';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  adminPaymentsQueryOptions,
  adminTransactionsQueryOptions,
  adminWalletsQueryOptions,
  useAdminMe,
} from '../_lib/api/queries';
import { useAdjustWalletMutation } from '../_lib/api/mutations';

export function AdminWalletView() {
  const me = useAdminMe().data;
  const wallets = useQuery(adminWalletsQueryOptions);
  const payments = useQuery(adminPaymentsQueryOptions);
  const transactions = useQuery(adminTransactionsQueryOptions);
  const adjust = useAdjustWalletMutation();
  const [userId, setUserId] = useState('');
  const [amount, setAmount] = useState('');
  const [reason, setReason] = useState('');
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setStatus(null);
    setError(null);
    const parsed = Number(amount);
    if (!userId) {
      setError('Choose a wallet first.');
      return;
    }
    if (!Number.isInteger(parsed) || parsed === 0) {
      setError('Amount must be a non-zero whole number.');
      return;
    }
    if (reason.trim().length < 3) {
      setError('Reason must be at least 3 characters.');
      return;
    }
    try {
      const wallet = await adjust.mutateAsync({
        userId,
        values: { amount: parsed, reason: reason.trim() },
      });
      setStatus(`Wallet updated. New balance: ${wallet.balance} credits.`);
      setAmount('');
      setReason('');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Admin · Finance"
        title="Wallets, payments & transactions"
        description="Read-only financial ledgers plus owner-only wallet balance adjustments."
      />

      {me?.is_owner ? (
        <form
          onSubmit={onSubmit}
          className="dash-card mb-6 p-5 sm:p-6"
          noValidate
        >
          <h2 className="text-[18px] font-extrabold text-ink">
            Adjust wallet balance
          </h2>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div>
              <label htmlFor="admin-wallet-user" className="dash-label">
                Wallet / user <span aria-hidden="true">*</span>
              </label>
              <select
                id="admin-wallet-user"
                className="dash-select"
                value={userId}
                onChange={(event) => setUserId(event.target.value)}
              >
                <option value="">Choose a wallet…</option>
                {(wallets.data ?? []).map((wallet) => (
                  <option key={wallet.user_id} value={wallet.user_id}>
                    {wallet.user_id} · {wallet.balance} credits
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="admin-wallet-amount" className="dash-label">
                Amount <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-wallet-amount"
                type="number"
                step={1}
                className="dash-input"
                placeholder="e.g. 100 or -50"
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
              />
            </div>
            <div>
              <label htmlFor="admin-wallet-reason" className="dash-label">
                Reason <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-wallet-reason"
                className="dash-input"
                placeholder="Support adjustment"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
            </div>
          </div>
          {error ? (
            <p
              role="alert"
              className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
            >
              {error}
            </p>
          ) : null}
          {status ? (
            <p
              role="status"
              className="mt-4 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2 text-[13px] font-semibold text-[#065f46]"
            >
              {status}
            </p>
          ) : null}
          <button
            type="submit"
            className="dash-btn dash-btn--primary mt-4"
            disabled={adjust.isPending}
          >
            {adjust.isPending ? 'Adjusting…' : 'Apply adjustment'}
          </button>
        </form>
      ) : (
        <p className="mb-6 border-2 border-dashed border-ink/20 bg-mist p-4 text-[13px] font-semibold text-ink/70">
          Wallet adjustments are available to owner admins only.
        </p>
      )}

      <section className="mb-6">
        <h2 className="mb-3 text-[18px] font-extrabold text-ink">Wallets</h2>
        {wallets.isPending ? (
          <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
            Loading wallets…
          </p>
        ) : wallets.isError ? (
          <p role="alert" className="dash-card p-5 text-[14px] text-ink">
            Could not load wallets.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {(wallets.data ?? []).map((wallet) => (
              <article key={wallet.id} className="dash-card p-4">
                <p className="font-mono text-[11px] break-all text-ink/60">
                  {wallet.user_id}
                </p>
                <p className="mt-2 text-[24px] font-extrabold text-ink">
                  {wallet.balance}{' '}
                  <span className="text-[13px] font-bold text-ink/60">
                    credits
                  </span>
                </p>
                <p className="mt-1 text-[12px] text-ink/60">
                  Updated{' '}
                  {formatDate(wallet.updated_at ?? wallet.created_at ?? null)}
                </p>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="mb-6">
        <h2 className="mb-3 text-[18px] font-extrabold text-ink">Payments</h2>
        <div className="dash-card overflow-x-auto">
          <table className="dash-table min-w-[680px]">
            <caption className="sr-only">Payments</caption>
            <thead>
              <tr>
                <th scope="col">Status</th>
                <th scope="col">Credits</th>
                <th scope="col">Stars</th>
                <th scope="col">User</th>
                <th scope="col">Created</th>
              </tr>
            </thead>
            <tbody>
              {(payments.data ?? []).map((payment) => (
                <tr key={payment.id}>
                  <td>{payment.status}</td>
                  <td>{payment.credits}</td>
                  <td>{payment.stars_amount}</td>
                  <td className="font-mono text-[11px] break-all">
                    {payment.user_id}
                  </td>
                  <td>{formatDate(payment.created_at ?? null)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-[18px] font-extrabold text-ink">
          Transactions
        </h2>
        <div className="dash-card overflow-x-auto">
          <table className="dash-table min-w-[680px]">
            <caption className="sr-only">Transactions</caption>
            <thead>
              <tr>
                <th scope="col">Type</th>
                <th scope="col">Amount</th>
                <th scope="col">Balance after</th>
                <th scope="col">Description</th>
                <th scope="col">Created</th>
              </tr>
            </thead>
            <tbody>
              {(transactions.data ?? []).map((transaction) => (
                <tr key={transaction.id}>
                  <td>{transaction.type}</td>
                  <td>{formatSignedCredits(transaction.amount)}</td>
                  <td>{transaction.balance_after}</td>
                  <td>{transaction.description ?? '—'}</td>
                  <td>{formatDate(transaction.created_at ?? null)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
