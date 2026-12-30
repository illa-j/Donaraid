'use client';

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Logo } from '@/shared/components/layout/Logo';
import { DashIcon } from '@/app/(dashboard)/_components/DashIcon';
import { useAdminMe } from '../_lib/api/queries';
import { useAdminLogoutMutation } from '../_lib/api/mutations';
import { AdminMobileDrawer, AdminNavLinks } from './AdminMobileDrawer';

export function AdminShell({ children }: { readonly children: ReactNode }) {
  const admin = useAdminMe().data;
  const router = useRouter();
  const logout = useAdminLogoutMutation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement | null>(null);
  const wasOpenRef = useRef(false);
  const handleOpenMenu = useCallback(() => setMobileOpen(true), []);
  const handleCloseMenu = useCallback(() => setMobileOpen(false), []);

  useEffect(() => {
    if (wasOpenRef.current && !mobileOpen) menuButtonRef.current?.focus();
    wasOpenRef.current = mobileOpen;
  }, [mobileOpen]);

  useEffect(() => {
    if (!mobileOpen) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [mobileOpen]);

  const handleLogout = useCallback(async () => {
    try {
      await logout.mutateAsync();
    } finally {
      router.replace('/admin/login');
    }
  }, [logout, router]);

  if (!admin) return null;

  return (
    <div className="dash-shell">
      <a href="#admin-content" className="skip-link">
        Skip to admin content
      </a>
      <aside
        aria-label="Admin sidebar"
        className="fixed inset-y-0 left-0 z-40 hidden w-[270px] flex-col overflow-y-auto border-r-2 border-ink bg-ink p-4 text-white lg:flex"
      >
        <Link
          href="/admin"
          className="mb-6 inline-flex items-center"
          aria-label="Donaraid admin home"
        >
          <Logo tone="light" priority />
        </Link>
        <AdminNavLinks admin={admin} />
        <div className="mt-auto border-t border-white/10 px-1 pt-4">
          <p className="text-[11px] font-bold tracking-wide text-mint uppercase">
            {admin.username} · {admin.is_owner ? 'Owner' : 'Moderator'}
          </p>
          <p className="mt-1 text-[11px] leading-relaxed text-white/65">
            Admin access is separate from creator accounts.
          </p>
          <button
            type="button"
            onClick={() => void handleLogout()}
            disabled={logout.isPending}
            className="dash-nav-link mt-3 w-full disabled:opacity-60"
          >
            <DashIcon name="logout" size={17} />
            {logout.isPending ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      </aside>

      {mobileOpen ? (
        <AdminMobileDrawer admin={admin} onClose={handleCloseMenu} />
      ) : null}

      <div className="flex min-h-svh flex-col lg:pl-[270px]">
        <header className="sticky top-0 z-30 flex h-[64px] items-center gap-3 border-b-2 border-ink bg-white px-4 md:px-6">
          <button
            ref={menuButtonRef}
            type="button"
            aria-label="Open admin navigation menu"
            aria-expanded={mobileOpen}
            aria-controls="admin-mobile-nav"
            onClick={handleOpenMenu}
            className="inline-flex h-10 w-10 flex-none items-center justify-center border-2 border-ink bg-white shadow-[2px_2px_0_#0b1324] lg:hidden"
          >
            <DashIcon name="menu" size={18} />
          </button>
          <Link
            href="/admin"
            className="hidden items-center sm:inline-flex lg:hidden"
          >
            <Logo priority />
          </Link>
          <p className="font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase lg:hidden">
            Admin
          </p>
          <p className="hidden font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase lg:block">
            Admin panel · {admin.is_owner ? 'Owner' : 'Moderator'}
          </p>
          <div className="ml-auto flex min-w-0 items-center gap-2">
            <span className="dash-badge dash-badge--neutral hidden sm:inline-flex">
              {admin.username}
            </span>
            <div className="lg:hidden">
              <button
                type="button"
                className="dash-btn dash-btn--secondary dash-btn--sm"
                onClick={() => void handleLogout()}
                disabled={logout.isPending}
              >
                Sign out
              </button>
            </div>
          </div>
        </header>
        <main
          id="admin-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1720px] flex-1 px-4 py-6 outline-none md:px-7 md:py-8"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
