'use client';

import Link from 'next/link';
import { formatNumber } from '../../../../_lib/format';
import { useWallet } from '../../../../_lib/selectors';
import { DashIcon } from '../../../../_components/DashIcon';

const STEPS = [
  {
    title: 'Queued & processing',
    text: 'The job is queued and runs on the backend. Follow its stage, progress and status in Generations.',
  },
  {
    title: 'Character created',
    text: 'When it finishes, a private character appears in your cast with its generated 3D model and preview.',
  },
  {
    title: 'Animate & publish',
    text: 'If the character is rigged, generate custom clips, then edit its profile or make it public.',
  },
];

export function NewCharacterSidebar() {
  const wallet = useWallet();
  return (
    <div className="flex flex-col gap-4">
      <section className="dash-card p-5">
        <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
          What happens next
        </p>
        <ol className="mt-4 flex list-none flex-col gap-4">
          {STEPS.map((step, index) => (
            <li key={step.title} className="flex gap-3">
              <span className="flex h-7 w-7 flex-none items-center justify-center border-2 border-ink bg-coin font-pixel text-[8px] text-ink">
                {index + 1}
              </span>
              <div>
                <p className="text-[13px] font-extrabold text-ink">
                  {step.title}
                </p>
                <p className="mt-1 text-[12px] leading-relaxed text-ink/60">
                  {step.text}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </section>
      <section className="dash-card dash-card--dark p-5 text-white">
        <p className="font-pixel text-[8px] tracking-[0.1em] text-mint uppercase">
          Wallet
        </p>
        <p className="mt-2 text-[24px] leading-none font-extrabold">
          {formatNumber(wallet.balance)}{' '}
          <span className="text-[13px] font-semibold text-white/55">
            credits
          </span>
        </p>
        <Link
          href="/dashboard/wallet"
          className="dash-btn dash-btn--mint mt-4 w-full"
        >
          <DashIcon name="coin" size={15} />
          Top up credits
        </Link>
      </section>
    </div>
  );
}
