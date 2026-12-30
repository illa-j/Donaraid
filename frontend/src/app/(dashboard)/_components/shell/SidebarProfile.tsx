'use client';

import { useRouter } from 'next/navigation';
import { memo } from 'react';
import { useUser } from '../../_lib/selectors';
import { useLogoutMutation } from '../../_lib/api/mutations';
import { DashIcon } from '../DashIcon';

function SidebarProfileInner({
  onNavigate,
}: {
  readonly onNavigate?: () => void;
}) {
  const user = useUser();
  const router = useRouter();
  const logout = useLogoutMutation();
  const initial = (user.first_name || 'D').charAt(0).toUpperCase();

  const handleLogout = async () => {
    try {
      await logout.mutateAsync();
    } finally {
      onNavigate?.();
      router.replace('/sign-in');
    }
  };

  return (
    <div className="mt-auto border-t border-white/10 pt-4">
      <div className="flex items-center gap-3 px-1">
        <span className="flex h-10 w-10 flex-none items-center justify-center border-2 border-mint bg-mint font-pixel text-[12px] text-ink">
          {initial}
        </span>
        <div className="min-w-0">
          <p className="truncate text-[14px] font-extrabold text-white">
            {user.first_name}
          </p>
          <p className="truncate text-[12px] font-semibold text-white/50">
            {user.username ? `@${user.username}` : 'Creator account'}
          </p>
        </div>
      </div>
      <button
        type="button"
        onClick={handleLogout}
        disabled={logout.isPending}
        className="dash-nav-link mt-3 w-full disabled:opacity-60"
      >
        <DashIcon name="logout" size={17} />
        {logout.isPending ? 'Signing out…' : 'Sign out'}
      </button>
      <p className="mt-3 px-1 text-[11px] leading-relaxed text-white/65">
        Your account data is synced through the secure API session. Overlay
        scenes stay local to this browser.
      </p>
    </div>
  );
}

export const SidebarProfile = memo(SidebarProfileInner);
