'use client';

import { useQueries, useQuery } from '@tanstack/react-query';
import { usePathname, useRouter } from 'next/navigation';
import { useCallback, useEffect, useRef, type ReactNode } from 'react';
import { ApiError, SESSION_EXPIRED_EVENT } from '@/shared/api/client';
import { dashboardBootstrapOptions, meQueryOptions } from '../_lib/api/queries';

function FullPageMessage({
  title,
  description,
  action,
}: {
  readonly title: string;
  readonly description: string;
  readonly action?: ReactNode;
}) {
  return (
    <main className="flex min-h-svh items-center justify-center bg-paper px-4 text-ink">
      <div className="dash-card w-full max-w-[460px] p-6 text-center">
        <p className="font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase">
          Creator dashboard
        </p>
        <h1 className="mt-3 text-[22px] font-extrabold">{title}</h1>
        <p className="mt-2 text-[14px] leading-relaxed text-ink/65">
          {description}
        </p>
        {action ? <div className="mt-5">{action}</div> : null}
      </div>
    </main>
  );
}

function DashboardDataGate({ children }: { readonly children: ReactNode }) {
  const results = useQueries({
    queries: dashboardBootstrapOptions.slice(1),
  });
  const pending = results.some((result) => result.isPending);
  if (pending) {
    return (
      <FullPageMessage
        title="Loading workspace…"
        description="Fetching your characters, overlays, triggers and wallet from the API."
      />
    );
  }
  return <>{children}</>;
}

export function DashboardAuthGate({
  children,
}: {
  readonly children: ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const redirectingRef = useRef(false);
  const meQuery = useQuery(meQueryOptions);

  const redirectToSignIn = useCallback(() => {
    if (redirectingRef.current) return;
    redirectingRef.current = true;
    const next = pathname && pathname !== '/dashboard' ? pathname : '';
    router.replace(
      next ? `/sign-in?next=${encodeURIComponent(next)}` : '/sign-in',
    );
  }, [pathname, router]);

  useEffect(() => {
    const handleExpired = () => redirectToSignIn();
    window.addEventListener(SESSION_EXPIRED_EVENT, handleExpired);
    return () =>
      window.removeEventListener(SESSION_EXPIRED_EVENT, handleExpired);
  }, [redirectToSignIn]);

  useEffect(() => {
    if (
      meQuery.error instanceof ApiError &&
      (meQuery.error.status === 401 || meQuery.error.status === 403)
    ) {
      redirectToSignIn();
    }
  }, [meQuery.error, redirectToSignIn]);

  if (meQuery.isPending) {
    return (
      <FullPageMessage
        title="Checking your session…"
        description="Verifying your secure sign-in cookies."
      />
    );
  }

  if (
    meQuery.error instanceof ApiError &&
    (meQuery.error.status === 401 || meQuery.error.status === 403)
  ) {
    return (
      <FullPageMessage
        title="Redirecting to sign in…"
        description="Your session has ended. Sign in again to open the dashboard."
      />
    );
  }

  if (meQuery.isError) {
    return (
      <FullPageMessage
        title="Could not load your account"
        description={
          meQuery.error instanceof Error
            ? meQuery.error.message
            : 'The API is not reachable right now.'
        }
        action={
          <button
            type="button"
            className="dash-btn dash-btn--primary"
            onClick={() => void meQuery.refetch()}
          >
            Try again
          </button>
        }
      />
    );
  }

  return <DashboardDataGate>{children}</DashboardDataGate>;
}
