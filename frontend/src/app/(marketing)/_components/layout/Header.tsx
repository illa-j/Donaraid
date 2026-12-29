'use client';

import { Logo } from '@/shared/components/layout/Logo';
import { cx } from '@/shared/lib/cx';
import { PixelIcon } from '../ui/PixelIcon';
import { HeaderActions } from './header/HeaderActions';
import { HeaderNavigation } from './header/HeaderNavigation';
import { MobileNavigationMenu } from './header/MobileNavigationMenu';
import { useHeaderMobileMenu } from './header/useHeaderMobileMenu';
import { useHeaderScroll } from './header/useHeaderScroll';

interface HeaderProps {
  /** Landing anchors stay on-page; subpages prefix them with `/#...`. */
  readonly home?: boolean;
}

export function Header({ home = true }: HeaderProps) {
  const base = home ? '' : '/';
  const scrolled = useHeaderScroll();
  const {
    mobileOpen,
    toggleMobileMenu,
    headerRef,
    menuButtonRef,
    handleMobileLink,
  } = useHeaderMobileMenu();

  return (
    <header
      ref={headerRef}
      className={cx(
        'fixed inset-x-0 top-0 z-50 border-b-2 transition-colors duration-200',
        !home || scrolled || mobileOpen
          ? 'border-ink/10 bg-white/92 backdrop-blur-md'
          : 'border-transparent bg-transparent',
      )}
    >
      <div className="container-x flex h-[72px] items-center justify-between gap-4">
        <a
          href={home ? '#top' : '/'}
          onClick={(event) => {
            if (home && mobileOpen) handleMobileLink(event, '#top');
          }}
          className="flex shrink-0 items-center"
          aria-label={home ? 'Donaraid — back to top' : 'Donaraid — home'}
        >
          <Logo priority />
        </a>

        <HeaderNavigation base={base} />

        <div className="ml-auto flex items-center gap-2">
          <HeaderActions base={base} />

          <button
            ref={menuButtonRef}
            type="button"
            aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
            onClick={toggleMobileMenu}
            className="inline-flex h-10 w-10 items-center justify-center border-2 border-ink bg-white shadow-[2px_2px_0_#0b1324] transition-transform active:translate-x-[2px] active:translate-y-[2px] active:shadow-none lg:hidden"
          >
            <PixelIcon
              name={mobileOpen ? 'close' : 'menu'}
              size={18}
              palette={{ k: '#0b1324' }}
            />
          </button>
        </div>
      </div>

      <MobileNavigationMenu
        open={mobileOpen}
        base={base}
        onNavigate={handleMobileLink}
      />
    </header>
  );
}
