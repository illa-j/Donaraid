import type { DashIconName } from '../DashIcon';

export interface NavItem {
  readonly href: string;
  readonly label: string;
  readonly icon: DashIconName;
  readonly exact?: boolean;
}

export const NAV_GROUPS: readonly {
  readonly label: string;
  readonly items: readonly NavItem[];
}[] = [
  {
    label: 'Workspace',
    items: [
      { href: '/dashboard', label: 'Overview', icon: 'overview', exact: true },
      {
        href: '/dashboard/characters',
        label: 'Characters',
        icon: 'characters',
      },
      {
        href: '/dashboard/animations',
        label: 'Animations',
        icon: 'animations',
      },
      {
        href: '/dashboard/collections',
        label: 'Collections',
        icon: 'collections',
      },
      {
        href: '/dashboard/generations',
        label: 'Generations',
        icon: 'generations',
      },
      { href: '/dashboard/wallet', label: 'Wallet', icon: 'wallet' },
    ],
  },
  {
    label: 'Live',
    items: [
      { href: '/dashboard/live', label: 'Live studio', icon: 'live' },
      { href: '/dashboard/channels', label: 'Channels', icon: 'channels' },
      { href: '/dashboard/overlays', label: 'Overlays', icon: 'overlays' },
      { href: '/dashboard/triggers', label: 'Triggers', icon: 'triggers' },
      { href: '/dashboard/live-events', label: 'Live events', icon: 'events' },
    ],
  },
  {
    label: 'Account',
    items: [
      { href: '/dashboard/settings', label: 'Settings', icon: 'settings' },
    ],
  },
];

export function isActive(pathname: string, item: NavItem): boolean {
  if (item.exact) return pathname === item.href;
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}
