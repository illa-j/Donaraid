'use client';

import Link from 'next/link';
import { useEffect, useRef } from 'react';
import { Logo } from '@/shared/components/layout/Logo';
import { DashIcon } from '../DashIcon';
import { SidebarNavigation } from './SidebarNavigation';
import { SidebarProfile } from './SidebarProfile';

export function DashboardMobileDrawer({
  onClose,
}: {
  readonly onClose: () => void;
}) {
  const panelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const panel = panelRef.current;
    if (!panel) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Tab') return;
      const focusable = Array.from(
        panel.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (!first || !last) return;
      const active = document.activeElement;
      if (event.shiftKey && (active === first || !panel.contains(active))) {
        event.preventDefault();
        last.focus();
      } else if (
        !event.shiftKey &&
        (active === last || !panel.contains(active))
      ) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      <button
        type="button"
        tabIndex={-1}
        aria-label="Close navigation menu"
        className="absolute inset-0 cursor-default bg-ink/65"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        id="dashboard-mobile-nav"
        role="dialog"
        aria-modal="true"
        aria-label="Dashboard navigation"
        className="absolute inset-y-0 left-0 flex w-[282px] max-w-[86vw] flex-col overflow-y-auto border-r-2 border-ink bg-ink p-4 text-white shadow-[8px_0_0_rgba(0,0,0,0.25)]"
      >
        <div className="mb-6 flex items-center justify-between">
          <Link
            href="/dashboard"
            onClick={onClose}
            className="inline-flex items-center"
            aria-label="Donaraid dashboard"
          >
            <Logo tone="light" priority />
          </Link>
          <button
            type="button"
            autoFocus
            aria-label="Close navigation menu"
            onClick={onClose}
            className="inline-flex h-10 w-10 items-center justify-center border-2 border-white/25 text-white"
          >
            <DashIcon name="close" size={18} />
          </button>
        </div>
        <SidebarNavigation onNavigate={onClose} />
        <SidebarProfile onNavigate={onClose} />
      </div>
    </div>
  );
}
