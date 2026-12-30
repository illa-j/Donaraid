'use client';

import Link from 'next/link';
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { Logo } from '@/shared/components/layout/Logo';
import { DashboardMobileDrawer } from './shell/DashboardMobileDrawer';
import { DashboardTopbar } from './shell/DashboardTopbar';
import { SidebarNavigation } from './shell/SidebarNavigation';
import { SidebarProfile } from './shell/SidebarProfile';

export function DashboardShell({ children }: { readonly children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement | null>(null);
  const wasOpenRef = useRef(false);
  const handleOpenMenu = useCallback(() => setMobileOpen(true), []);
  const handleCloseMenu = useCallback(() => setMobileOpen(false), []);

  useEffect(() => {
    if (wasOpenRef.current && !mobileOpen) {
      menuButtonRef.current?.focus();
    }
    wasOpenRef.current = mobileOpen;
  }, [mobileOpen]);

  useEffect(() => {
    if (!mobileOpen) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false);
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [mobileOpen]);

  return (
    <div className="dash-shell">
      <a href="#dashboard-main" className="skip-link">
        Skip to dashboard content
      </a>
      <aside
        aria-label="Dashboard sidebar"
        className="fixed inset-y-0 left-0 z-40 hidden w-[252px] flex-col overflow-y-auto border-r-2 border-ink bg-ink p-4 text-white lg:flex"
      >
        <Link
          href="/dashboard"
          className="mb-6 inline-flex items-center"
          aria-label="Donaraid dashboard"
        >
          <Logo tone="light" priority />
        </Link>
        <SidebarNavigation />
        <SidebarProfile />
      </aside>
      {mobileOpen ? <DashboardMobileDrawer onClose={handleCloseMenu} /> : null}
      <div className="flex min-h-svh flex-col lg:pl-[252px]">
        <DashboardTopbar
          mobileOpen={mobileOpen}
          onOpenMenu={handleOpenMenu}
          menuButtonRef={menuButtonRef}
        />
        <main
          id="dashboard-main"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1720px] flex-1 px-4 py-6 outline-none md:px-7 md:py-8"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
