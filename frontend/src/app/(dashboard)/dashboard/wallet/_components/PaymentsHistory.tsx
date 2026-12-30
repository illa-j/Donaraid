'use client';

import { formatDateTime, formatNumber } from '../../../_lib/format';
import { usePayments } from '../../../_lib/selectors';
import { EmptyState } from '../../../_components/EmptyState';
import { PaymentStatusBadge } from '../../../_components/StatusBadge';

export function PaymentsHistory() {
  const payments = usePayments();
  return (
    <section className="dash-card min-w-0 overflow-hidden">
      <div className="border-b-2 border-ink p-5">
        <h2 className="text-[18px] font-extrabold text-ink">Payments</h2>
        <p className="mt-1 text-[13px] text-ink/60">
          Telegram Stars top-up history.
        </p>
      </div>
      {payments.length === 0 ? (
        <div className="p-5">
          <EmptyState
            icon="coin"
            title="No payments yet"
            description="Your completed Telegram Stars top-ups will appear here."
          />
        </div>
      ) : (
        <>
          <ul
            aria-label="Payments"
            className="divide-y-2 divide-ink/10 md:hidden"
          >
            {payments.map((payment) => (
              <li key={payment.id} className="p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[13px] font-extrabold text-ink">
                    {formatNumber(payment.credits)} credits ·{' '}
                    {formatNumber(payment.stars_amount)} ★
                  </span>
                  <PaymentStatusBadge status={payment.status} />
                </div>
                <p className="mt-1.5 text-[12px] font-semibold text-ink/65">
                  {formatDateTime(payment.created_at)}
                </p>
              </li>
            ))}
          </ul>
          <div
            role="region"
            aria-label="Payments table"
            tabIndex={0}
            className="hidden overflow-x-auto md:block"
          >
            <table className="dash-table min-w-[460px]">
              <thead>
                <tr>
                  <th scope="col">Date</th>
                  <th scope="col">Credits</th>
                  <th scope="col">Stars</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {payments.map((payment) => (
                  <tr key={payment.id}>
                    <td className="text-[12px] font-semibold whitespace-nowrap text-ink/65">
                      {formatDateTime(payment.created_at)}
                    </td>
                    <td className="font-extrabold text-ink">
                      {formatNumber(payment.credits)}
                    </td>
                    <td className="font-bold text-ink/70">
                      {formatNumber(payment.stars_amount)} ★
                    </td>
                    <td>
                      <PaymentStatusBadge status={payment.status} />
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
