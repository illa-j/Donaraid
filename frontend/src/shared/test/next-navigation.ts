import { vi } from 'vitest';

/**
 * Shared factory for the `next/navigation` module mock used by client
 * component tests. Pair with `vi.mock('next/navigation', ...)` in the test.
 */
export function createNextNavigationMock(initialPathname = '/dashboard') {
  const replace = vi.fn();
  const push = vi.fn();
  const prefetch = vi.fn();
  const refresh = vi.fn();
  let pathname = initialPathname;
  return {
    replace,
    push,
    prefetch,
    refresh,
    getPathname: () => pathname,
    setPathname: (next: string) => {
      pathname = next;
    },
    useRouter: () => ({ replace, push, prefetch, refresh }),
    usePathname: () => pathname,
  };
}
