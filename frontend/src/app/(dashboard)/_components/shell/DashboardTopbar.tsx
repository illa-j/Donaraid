'use client';

import Link from 'next/link';
import type { RefObject } from 'react';
import { Logo } from '@/shared/components/layout/Logo';
import { formatNumber } from '@/shared/lib/format';
import { useUser, useWallet } from '../../_lib/selectors';
import { DashIcon } from '../DashIcon';

export function DashboardTopbar({
  mobileOpen,
  onOpenMenu,
  menuButtonRef,
}: {
  readonly mobileOpen: boolean;
  readonly onOpenMenu: () => void;
  readonly menuButtonRef?: RefObject<HTMLButtonElement | null>;
}) {
  const user = useUser();
  const wallet = useWallet();
  const initial = (user.first_name || 'D').charAt(0).toUpperCase();
  return (
    <header className="sticky top-0 z-30 flex h-[64px] items-center gap-3 border-b-2 border-ink bg-white px-4 md:px-6">
      <button
        ref={menuButtonRef}
        type="button"
        aria-label="Open navigation menu"
        aria-expanded={mobileOpen}
        aria-controls="dashboard-mobile-nav"
        onClick={onOpenMenu}
        className="inline-flex h-10 w-10 flex-none items-center justify-center border-2 border-ink bg-white shadow-[2px_2px_0_#0b1324] lg:hidden"
      >
        <DashIcon name="menu" size={18} />
      </button>
      <Link href="/dashboard" className="inline-flex items-center lg:hidden">
        <Logo priority />
      </Link>
      <p className="hidden font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase lg:block">
        Creator dashboard
      </p>
      <div className="ml-auto flex items-center gap-2 sm:gap-3">
        <Link
          href="/dashboard/wallet"
          className="inline-flex items-center gap-1.5 border-2 border-ink bg-coin px-2.5 py-1.5 text-[12px] font-extrabold text-ink shadow-[2px_2px_0_#0b1324] transition-transform hover:-translate-y-0.5"
        >
          <span className="sr-only">Wallet: </span>
          <DashIcon name="coin" size={15} />
          {formatNumber(wallet.balance)}
          <span className="hidden sm:inline">credits</span>
        </Link>
        <Link
          href="/dashboard/settings"
          className="hidden items-center gap-2 border-2 border-ink bg-white px-2 py-1.5 text-[12px] font-extrabold text-ink shadow-[2px_2px_0_#0b1324] sm:inline-flex"
        >
          <span className="flex h-6 w-6 items-center justify-center bg-ink font-pixel text-[8px] text-mint">
            {initial}
          </span>
          <span className="max-w-[110px] truncate">{user.first_name}</span>
        </Link>
      </div>
    </header>
  );
}
