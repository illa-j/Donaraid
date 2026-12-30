'use client';

import Link from 'next/link';
import { formatNumber } from '../../../_lib/format';
import {
  useAnimations,
  useCharacters,
  useGenerations,
  useWallet,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

const ACTIVE_STATUSES = new Set(['pending', 'queued', 'processing']);

export function OverviewStats() {
  const wallet = useWallet();
  const characters = useCharacters();
  const animations = useAnimations();
  const generations = useGenerations();
  const activeGenerations = generations.filter((item) =>
    ACTIVE_STATUSES.has(item.status),
  );
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Link
        href="/dashboard/wallet"
        className="dash-card dash-stat-strip block p-4 transition-transform hover:-translate-y-0.5"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Wallet balance
          </span>
          <span className="flex h-8 w-8 items-center justify-center border-2 border-ink bg-coin">
            <DashIcon name="coin" size={16} />
          </span>
        </div>
        <p className="mt-4 text-[32px] leading-none font-extrabold text-ink">
          {formatNumber(wallet.balance)}
        </p>
        <p className="mt-2 text-[12px] font-semibold text-ink/60">
          credits · 1 credit = 1 Telegram Star
        </p>
      </Link>
      <Link
        href="/dashboard/characters"
        className="dash-card dash-stat-strip block p-4 transition-transform hover:-translate-y-0.5"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Characters
          </span>
          <span className="flex h-8 w-8 items-center justify-center border-2 border-ink bg-mint">
            <DashIcon name="characters" size={16} />
          </span>
        </div>
        <p className="mt-4 text-[32px] leading-none font-extrabold text-ink">
          {formatNumber(characters.length)}
        </p>
        <p className="mt-2 text-[12px] font-semibold text-ink/60">
          {characters.filter((item) => item.is_public).length} public ·{' '}
          {characters.filter((item) => !item.is_public).length} private
        </p>
      </Link>
      <Link
        href="/dashboard/animations"
        className="dash-card dash-stat-strip block p-4 transition-transform hover:-translate-y-0.5"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Animations
          </span>
          <span className="flex h-8 w-8 items-center justify-center border-2 border-ink bg-mist">
            <DashIcon name="animations" size={16} />
          </span>
        </div>
        <p className="mt-4 text-[32px] leading-none font-extrabold text-ink">
          {formatNumber(animations.length)}
        </p>
        <p className="mt-2 text-[12px] font-semibold text-ink/60">
          across {new Set(animations.map((item) => item.character_id)).size}{' '}
          character(s)
        </p>
      </Link>
      <Link
        href="/dashboard/generations"
        className="dash-card dash-stat-strip block p-4 transition-transform hover:-translate-y-0.5"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
            Active jobs
          </span>
          <span className="flex h-8 w-8 items-center justify-center border-2 border-ink bg-white">
            <DashIcon name="generations" size={16} />
          </span>
        </div>
        <p className="mt-4 text-[32px] leading-none font-extrabold text-ink">
          {formatNumber(activeGenerations.length)}
        </p>
        <p className="mt-2 text-[12px] font-semibold text-ink/60">
          {generations.length} total generation
          {generations.length === 1 ? '' : 's'}
        </p>
      </Link>
    </div>
  );
}
