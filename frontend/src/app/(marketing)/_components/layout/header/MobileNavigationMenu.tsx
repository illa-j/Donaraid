import type { MouseEvent as ReactMouseEvent } from 'react';
import { PRIMARY_NAVIGATION } from '../../data/navigation';
import { ButtonLink } from '../../ui/ButtonLink';

interface MobileNavigationMenuProps {
  readonly open: boolean;
  readonly base?: string;
  readonly onNavigate: (
    event: ReactMouseEvent<HTMLAnchorElement>,
    href: string,
  ) => void;
}

export function MobileNavigationMenu({
  open,
  base = '',
  onNavigate,
}: MobileNavigationMenuProps) {
  return (
    <div
      id="mobile-navigation"
      hidden={!open}
      className="absolute inset-x-0 top-full h-[calc(100svh-72px)] overflow-y-auto overscroll-contain border-b-2 border-ink/10 bg-white lg:hidden"
    >
      <nav
        aria-label="Mobile navigation"
        className="container-x flex min-h-full flex-col pt-2 pb-8"
      >
        <ul className="flex flex-col">
          {PRIMARY_NAVIGATION.map((item, index) => (
            <li key={item.href} className="border-b-2 border-ink/10">
              <a
                href={`${base}${item.href}`}
                onClick={(event) => onNavigate(event, `${base}${item.href}`)}
                className="flex items-baseline gap-4 py-4 text-[22px] font-extrabold tracking-[-0.01em] text-ink"
              >
                <span
                  aria-hidden="true"
                  className="font-pixel text-[9px] text-ink/65"
                >
                  {String(index + 1).padStart(2, '0')}
                </span>
                {item.label}
              </a>
            </li>
          ))}
        </ul>

        <div className="mt-auto flex flex-col gap-3 pt-10">
          <ButtonLink
            href="/sign-up"
            variant="primary"
            className="w-full"
            onClick={(event) => onNavigate(event, '/sign-up')}
          >
            Sign up
          </ButtonLink>
          <ButtonLink
            href="/sign-in"
            variant="secondary"
            className="w-full"
            onClick={(event) => onNavigate(event, '/sign-in')}
          >
            Sign in
          </ButtonLink>
          <p className="mt-1 text-center text-[13px] font-semibold text-ink/65">
            60 free minutes at launch · Pay as you go
          </p>
        </div>
      </nav>
    </div>
  );
}
