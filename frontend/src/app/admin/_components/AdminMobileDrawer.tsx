'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef } from 'react';
import { Logo } from '@/shared/components/layout/Logo';
import { DashIcon } from '@/app/(dashboard)/_components/DashIcon';
import {
  ADMIN_NAV_GROUPS,
  isAdminNavActive,
  type AdminNavItem,
} from '../_lib/admin-nav';
import type { AdminDto } from '../_lib/api/schemas';

export function AdminMobileDrawer({
  admin,
  onClose,
}: {
  readonly admin: AdminDto;
  readonly onClose: () => void;
}) {
  const panelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const panel = panelRef.current;
    if (!panel) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
        return;
      }
      if (event.key !== 'Tab') return;
      const focusable = Array.from(
        panel.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (!first || !last) return;
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      <button
        type="button"
        tabIndex={-1}
        aria-label="Close admin navigation menu"
        className="absolute inset-0 cursor-default bg-ink/65"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        id="admin-mobile-nav"
        role="dialog"
        aria-modal="true"
        aria-label="Admin navigation"
        className="absolute inset-y-0 left-0 flex w-[282px] max-w-[86vw] flex-col overflow-y-auto border-r-2 border-ink bg-ink p-4 text-white shadow-[8px_0_0_rgba(0,0,0,0.25)]"
      >
        <div className="mb-6 flex items-center justify-between">
          <Link
            href="/admin"
            onClick={onClose}
            className="inline-flex items-center"
            aria-label="Donaraid admin home"
          >
            <Logo tone="light" priority />
          </Link>
          <button
            type="button"
            autoFocus
            aria-label="Close admin navigation menu"
            onClick={onClose}
            className="inline-flex h-10 w-10 items-center justify-center border-2 border-white/25 text-white"
          >
            <DashIcon name="close" size={18} />
          </button>
        </div>
        <AdminNavLinks admin={admin} onNavigate={onClose} />
      </div>
    </div>
  );
}

export function AdminNavLinks({
  admin,
  onNavigate,
}: {
  readonly admin: AdminDto;
  readonly onNavigate?: () => void;
}) {
  const pathname = usePathname();
  return (
    <nav aria-label="Admin navigation" className="flex flex-col gap-5">
      {ADMIN_NAV_GROUPS.map((group) => {
        const items = group.items.filter(
          (item: AdminNavItem) => !item.ownerOnly || admin.is_owner,
        );
        if (items.length === 0) return null;
        return (
          <div key={group.label} className="flex flex-col gap-1">
            <p className="mb-1 px-3 font-pixel text-[7px] tracking-[0.12em] text-white/65 uppercase">
              {group.label}
            </p>
            {items.map((item) => {
              const active = isAdminNavActive(pathname, item);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onNavigate}
                  aria-current={active ? 'page' : undefined}
                  className={`dash-nav-link ${active ? 'is-active' : ''}`}
                >
                  <DashIcon name={item.icon} size={17} />
                  {item.label}
                </Link>
              );
            })}
          </div>
        );
      })}
    </nav>
  );
}
