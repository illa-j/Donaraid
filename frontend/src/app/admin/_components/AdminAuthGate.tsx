'use client';

import { useCallback, useEffect, useRef, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { ApiError } from '@/shared/api/client';
import { ADMIN_SESSION_EXPIRED_EVENT } from '../_lib/api/client';
import { adminMeQueryOptions } from '../_lib/api/queries';
import { useQuery } from '@tanstack/react-query';

export function AdminAuthGate({ children }: { readonly children: ReactNode }) {
  const router = useRouter();
  const redirectingRef = useRef(false);
  const me = useQuery(adminMeQueryOptions);

  const redirectToLogin = useCallback(() => {
    if (redirectingRef.current) return;
    redirectingRef.current = true;
    router.replace('/admin/login');
  }, [router]);

  useEffect(() => {
    const handleExpired = () => redirectToLogin();
    window.addEventListener(ADMIN_SESSION_EXPIRED_EVENT, handleExpired);
    return () =>
      window.removeEventListener(ADMIN_SESSION_EXPIRED_EVENT, handleExpired);
  }, [redirectToLogin]);

  useEffect(() => {
    if (
      me.error instanceof ApiError &&
      (me.error.status === 401 || me.error.status === 403)
    ) {
      redirectToLogin();
    }
  }, [me.error, redirectToLogin]);

  if (me.isPending) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-paper px-4 text-ink">
        <div className="dash-card w-full max-w-[460px] p-6 text-center">
          <p className="font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase">
            Admin panel
          </p>
          <h1 className="mt-3 text-[22px] font-extrabold">
            Checking admin session…
          </h1>
          <p className="mt-2 text-[14px] leading-relaxed text-ink/65">
            Verifying your secure admin cookies.
          </p>
        </div>
      </main>
    );
  }

  if (
    me.error instanceof ApiError &&
    (me.error.status === 401 || me.error.status === 403)
  ) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-paper px-4 text-ink">
        <div className="dash-card w-full max-w-[460px] p-6 text-center">
          <h1 className="text-[22px] font-extrabold">
            Redirecting to admin sign in…
          </h1>
        </div>
      </main>
    );
  }

  if (me.isError) {
    return (
      <main className="flex min-h-svh items-center justify-center bg-paper px-4 text-ink">
        <div className="dash-card w-full max-w-[460px] p-6 text-center">
          <h1 className="text-[22px] font-extrabold">
            Could not load admin session
          </h1>
          <p className="mt-2 text-[14px] leading-relaxed text-ink/65">
            {me.error instanceof Error
              ? me.error.message
              : 'The API is unavailable right now.'}
          </p>
          <button
            type="button"
            className="dash-btn dash-btn--primary mt-5"
            onClick={() => void me.refetch()}
          >
            Try again
          </button>
        </div>
      </main>
    );
  }

  return <>{children}</>;
}
