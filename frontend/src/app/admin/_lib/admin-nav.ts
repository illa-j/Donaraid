import type { DashIconName } from '@/app/(dashboard)/_components/DashIcon';

export interface AdminNavItem {
  readonly href: string;
  readonly label: string;
  readonly icon: DashIconName;
  readonly exact?: boolean;
  readonly ownerOnly?: boolean;
}

export const ADMIN_NAV_GROUPS: readonly {
  readonly label: string;
  readonly items: readonly AdminNavItem[];
}[] = [
  {
    label: 'Administration',
    items: [
      { href: '/admin', label: 'Overview', icon: 'overview', exact: true },
      { href: '/admin/users', label: 'Users', icon: 'characters' },
      { href: '/admin/wallet', label: 'Wallet & payments', icon: 'wallet' },
    ],
  },
  {
    label: 'Content',
    items: [
      {
        href: '/admin/content/characters',
        label: 'Characters',
        icon: 'characters',
      },
      {
        href: '/admin/content/animations',
        label: 'Animations',
        icon: 'animations',
      },
      {
        href: '/admin/content/collections',
        label: 'Collections',
        icon: 'collections',
      },
      {
        href: '/admin/content/generations',
        label: 'Generations',
        icon: 'generations',
      },
      {
        href: '/admin/content/live-channels',
        label: 'Channels',
        icon: 'channels',
      },
      { href: '/admin/content/overlays', label: 'Overlays', icon: 'overlays' },
      {
        href: '/admin/content/live-triggers',
        label: 'Triggers',
        icon: 'triggers',
      },
      {
        href: '/admin/content/live-events',
        label: 'Live events',
        icon: 'events',
      },
    ],
  },
  {
    label: 'System',
    items: [
      {
        href: '/admin/admins',
        label: 'Admins',
        icon: 'settings',
        ownerOnly: true,
      },
      { href: '/admin/settings', label: 'Settings', icon: 'settings' },
    ],
  },
];

export function isAdminNavActive(
  pathname: string,
  item: AdminNavItem,
): boolean {
  if (item.exact) return pathname === item.href;
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}
