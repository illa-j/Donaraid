'use client';

import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useCreateStarsInvoiceMutation } from '../../_lib/api/mutations';
import { queryKeys } from '../../_lib/api/queries';
import { formatNumber } from '../../_lib/format';
import { useGenerationCosts, usePayments } from '../../_lib/selectors';
import { PageHeader } from '../../_components/PageHeader';
import { CreditCostsCard } from './_components/CreditCostsCard';
import { PaymentsHistory } from './_components/PaymentsHistory';
import { TopUpPackages } from './_components/TopUpPackages';
import { TransactionsLedger } from './_components/TransactionsLedger';
import { WalletBalanceCard } from './_components/WalletBalanceCard';

export default function WalletPage() {
  const costs = useGenerationCosts();
  const createInvoice = useCreateStarsInvoiceMutation();
  const queryClient = useQueryClient();
  const payments = usePayments();
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const seenCompleted = useRef<Set<string> | null>(null);

  useEffect(() => {
    const completed = payments
      .filter((payment) => payment.status === 'completed')
      .map((payment) => payment.id);
    if (seenCompleted.current === null) {
      seenCompleted.current = new Set(completed);
      return;
    }
    const newlyCompleted = completed.filter(
      (id) => !seenCompleted.current?.has(id),
    );
    seenCompleted.current = new Set(completed);
    if (newlyCompleted.length > 0) {
      void queryClient.invalidateQueries({ queryKey: queryKeys.wallet });
      void queryClient.invalidateQueries({ queryKey: queryKeys.transactions });
      setError(null);
      setNotice('Payment completed — credits added to your balance.');
    }
  }, [payments, queryClient]);

  const handleTopUp = async (credits: number) => {
    setError(null);
    setNotice(null);
    const popup = window.open('', '_blank');
    if (popup) popup.opener = null;
    try {
      const invoice = await createInvoice.mutateAsync(credits);
      if (popup) {
        popup.location.href = invoice.invoice_link;
      } else {
        window.open(invoice.invoice_link, '_blank', 'noopener,noreferrer');
      }
      setNotice(
        `Invoice created for ${formatNumber(credits)} credits (${formatNumber(invoice.stars)} Telegram Stars). Complete the payment in Telegram — your balance updates here automatically.`,
      );
    } catch (cause) {
      popup?.close();
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Billing"
        title="Wallet"
        description="Credits power character and animation generations. Top up with Telegram Stars at 1 credit = 1 Star — no subscription, pay as you go."
      />
      <div className="mb-5 border-2 border-dashed border-ink/35 bg-white px-4 py-3 text-[12px] leading-relaxed font-semibold text-ink/65">
        Top-ups open a Telegram Stars invoice and are credited after Telegram
        confirms the payment. Generation pricing and streaming rates are
        placeholders until RunPod and live billing are connected.
      </div>
      {notice ? (
        <p
          role="status"
          className="mb-5 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2.5 text-[13px] font-semibold text-[#065f46]"
        >
          {notice}
        </p>
      ) : null}
      {error ? (
        <p
          role="alert"
          className="mb-5 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2.5 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
        <WalletBalanceCard />
        <CreditCostsCard costs={costs} />
      </div>
      <TopUpPackages onTopUp={(credits) => void handleTopUp(credits)} />
      <div className="mt-6 grid grid-cols-1 gap-6 2xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
        <TransactionsLedger />
        <PaymentsHistory />
      </div>
    </div>
  );
}
