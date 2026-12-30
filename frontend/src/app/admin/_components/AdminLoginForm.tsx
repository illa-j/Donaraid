'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import { adminLoginSchema, type AdminLoginValues } from '../_lib/api/schemas';
import { useAdminLoginMutation } from '../_lib/api/mutations';

export function AdminLoginForm() {
  const router = useRouter();
  const login = useAdminLoginMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<AdminLoginValues>({
    resolver: zodResolver(adminLoginSchema),
    defaultValues: { username: '', password: '' },
  });
  const error =
    serverError ?? errors.username?.message ?? errors.password?.message;

  const onSubmit = async (values: AdminLoginValues) => {
    setServerError(null);
    try {
      await login.mutateAsync(values);
      router.replace('/admin');
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="dash-card w-full max-w-[440px] p-6 sm:p-8"
      noValidate
    >
      <p className="font-pixel text-[9px] tracking-[0.12em] text-ink/65 uppercase">
        Donaraid administration
      </p>
      <h1 className="mt-3 text-[24px] font-extrabold text-ink">
        Admin sign in
      </h1>
      <p className="mt-2 text-[13px] leading-relaxed text-ink/65">
        Use your administrator username and password. Admin sessions are
        separate from creator accounts.
      </p>

      <div className="mt-6 flex flex-col gap-4">
        <div>
          <label htmlFor="admin-login-username" className="dash-label">
            Username
          </label>
          <input
            id="admin-login-username"
            className="dash-input"
            autoComplete="username"
            aria-invalid={Boolean(errors.username)}
            aria-describedby={error ? 'admin-login-error' : undefined}
            {...register('username')}
          />
        </div>
        <div>
          <label htmlFor="admin-login-password" className="dash-label">
            Password
          </label>
          <input
            id="admin-login-password"
            type="password"
            className="dash-input"
            autoComplete="current-password"
            aria-invalid={Boolean(errors.password)}
            aria-describedby={error ? 'admin-login-error' : undefined}
            {...register('password')}
          />
        </div>
        {error ? (
          <p
            id="admin-login-error"
            role="alert"
            className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
          >
            {error}
          </p>
        ) : null}
        <button
          type="submit"
          className="dash-btn dash-btn--primary w-full"
          disabled={login.isPending}
        >
          {login.isPending ? 'Signing in…' : 'Sign in to admin'}
        </button>
      </div>
    </form>
  );
}
