'use client';

import {
  useEffect,
  useRef,
  useState,
  type MouseEvent as ReactMouseEvent,
} from 'react';

/**
 * State + a11y wiring for the mobile navigation panel: locks page scroll,
 * marks the rest of the page inert, traps Tab inside the header, closes on
 * Escape and smooth-scrolls to in-page anchors without losing focus.
 */
export function useHeaderMobileMenu() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const headerRef = useRef<HTMLElement | null>(null);
  const menuButtonRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const desktopQuery = window.matchMedia('(min-width: 1024px)');
    const handleViewportChange = (event: MediaQueryListEvent) => {
      if (event.matches) setMobileOpen(false);
    };

    desktopQuery.addEventListener('change', handleViewportChange);
    return () => {
      desktopQuery.removeEventListener('change', handleViewportChange);
    };
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;

    const main = document.getElementById('main-content');
    const footer = document.getElementById('site-footer');
    const skipLink = document.querySelector<HTMLElement>('.skip-link');
    const previousOverflow = document.body.style.overflow;

    main?.setAttribute('inert', '');
    footer?.setAttribute('inert', '');
    skipLink?.setAttribute('inert', '');
    document.body.style.overflow = 'hidden';

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileOpen(false);
        menuButtonRef.current?.focus();
        return;
      }

      if (event.key !== 'Tab') return;

      const header = headerRef.current;
      if (!header) return;

      const focusableElements = Array.from(
        header.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((element) => element.offsetParent !== null);

      const first = focusableElements[0];
      const last = focusableElements[focusableElements.length - 1];
      if (!first || !last) return;

      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener('keydown', handleKeyDown);

    return () => {
      main?.removeAttribute('inert');
      footer?.removeAttribute('inert');
      skipLink?.removeAttribute('inert');
      document.body.style.overflow = previousOverflow;
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [mobileOpen]);

  const handleMobileLink = (
    event: ReactMouseEvent<HTMLAnchorElement>,
    href: string,
  ) => {
    if (!href.startsWith('#')) {
      setMobileOpen(false);
      return;
    }

    event.preventDefault();
    const targetId = href.slice(1);
    setMobileOpen(false);

    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        const target = document.getElementById(targetId);
        if (!target) return;

        const reduceMotion = window.matchMedia(
          '(prefers-reduced-motion: reduce)',
        ).matches;

        target.scrollIntoView({
          behavior: reduceMotion ? 'auto' : 'smooth',
          block: 'start',
        });
        target.focus({ preventScroll: true });
        window.history.replaceState(null, '', href);
      });
    });
  };

  const toggleMobileMenu = () => setMobileOpen((open) => !open);

  return {
    mobileOpen,
    toggleMobileMenu,
    headerRef,
    menuButtonRef,
    handleMobileLink,
  };
}
