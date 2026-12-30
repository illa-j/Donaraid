'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { memo } from 'react';
import { cx } from '@/shared/lib/cx';
import { DashIcon } from '../DashIcon';
import { NAV_GROUPS, isActive } from './nav';

function SidebarNavigationInner({
  onNavigate,
}: {
  readonly onNavigate?: () => void;
}) {
  const pathname = usePathname();
  return (
    <nav aria-label="Dashboard navigation" className="flex flex-col gap-5">
      {NAV_GROUPS.map((group) => (
        <div key={group.label} className="flex flex-col gap-1">
          <p className="mb-1 px-3 font-pixel text-[7px] tracking-[0.12em] text-white/65 uppercase">
            {group.label}
          </p>
          {group.items.map((item) => {
            const active = isActive(pathname, item);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onNavigate}
                aria-current={active ? 'page' : undefined}
                className={cx('dash-nav-link', active && 'is-active')}
              >
                <DashIcon name={item.icon} size={18} />
                {item.label}
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

export const SidebarNavigation = memo(SidebarNavigationInner);
