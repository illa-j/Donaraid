'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cx } from '@/shared/lib/cx';
import { useHasLiveSession } from '../../_lib/selectors';
import { DashIcon } from '../DashIcon';
import { NAV_GROUPS, isActive } from './nav';

export function SidebarNavigation({
  onNavigate,
}: {
  readonly onNavigate?: () => void;
}) {
  const pathname = usePathname();
  const isLive = useHasLiveSession();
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
                {item.href === '/dashboard/live' && isLive ? (
                  <span className="ml-auto border border-ink bg-rose px-1 py-0.5 font-pixel text-[6px] leading-none tracking-[0.06em] text-ink uppercase">
                    On air
                  </span>
                ) : null}
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}
