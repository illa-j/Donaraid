import { PRIMARY_NAVIGATION } from '../../data/navigation';

interface HeaderNavigationProps {
  readonly base?: string;
}

export function HeaderNavigation({ base = '' }: HeaderNavigationProps) {
  return (
    <nav
      aria-label="Main navigation"
      className="hidden items-center gap-6 lg:flex"
    >
      {PRIMARY_NAVIGATION.map((item) => (
        <a
          key={item.href}
          href={`${base}${item.href}`}
          className="text-[14px] font-bold text-ink/70 underline decoration-2 underline-offset-[6px] transition-colors hover:text-ink hover:decoration-ink"
        >
          {item.label}
        </a>
      ))}
    </nav>
  );
}
