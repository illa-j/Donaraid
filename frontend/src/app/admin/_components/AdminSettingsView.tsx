'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { toApiErrorMessage } from '@/shared/api/client';
import { useAdminMe } from '../_lib/api/queries';
import { useChangePasswordMutation } from '../_lib/api/mutations';
import {
  changePasswordSchema,
  type ChangePasswordValues,
} from '../_lib/api/schemas';

export function AdminSettingsView() {
  const admin = useAdminMe().data;
  const router = useRouter();
  const changePassword = useChangePasswordMutation();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ChangePasswordValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      current_password: '',
      new_password: '',
      confirm_password: '',
    },
  });

  const onSubmit = async (values: ChangePasswordValues) => {
    setError(null);
    try {
      await changePassword.mutateAsync({
        current_password: values.current_password,
        new_password: values.new_password,
      });
      router.replace('/admin/login');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Admin · Account"
        title="Admin settings"
        description="Review your admin identity and rotate the password. Changing the password signs out every admin session."
      />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <section className="dash-card p-5">
          <h2 className="text-[18px] font-extrabold text-ink">Identity</h2>
          <dl className="mt-4 flex flex-col gap-3 text-[13px]">
            <div>
              <dt className="font-bold text-ink/60">Username</dt>
              <dd className="mt-0.5 font-extrabold text-ink">
                {admin?.username ?? '—'}
              </dd>
            </div>
            <div>
              <dt className="font-bold text-ink/60">Role</dt>
              <dd className="mt-0.5 font-extrabold text-ink">
                {admin?.is_owner ? 'Owner' : 'Moderator'}
              </dd>
            </div>
            <div>
              <dt className="font-bold text-ink/60">Admin ID</dt>
              <dd className="mt-0.5 font-mono text-[12px] break-all text-ink/70">
                {admin?.id ?? '—'}
              </dd>
            </div>
          </dl>
        </section>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="dash-card p-5 sm:p-6"
          noValidate
        >
          <h2 className="text-[18px] font-extrabold text-ink">
            Change password
          </h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Passwords need 8+ characters with uppercase, lowercase and a digit.
          </p>
          <div className="mt-4 flex flex-col gap-4">
            <div>
              <label htmlFor="admin-current-password" className="dash-label">
                Current password <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-current-password"
                type="password"
                className="dash-input"
                autoComplete="current-password"
                aria-invalid={Boolean(errors.current_password)}
                {...register('current_password')}
              />
            </div>
            <div>
              <label htmlFor="admin-new-password" className="dash-label">
                New password <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-new-password"
                type="password"
                className="dash-input"
                autoComplete="new-password"
                aria-invalid={Boolean(errors.new_password)}
                {...register('new_password')}
              />
            </div>
            <div>
              <label htmlFor="admin-confirm-password" className="dash-label">
                Confirm new password <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-confirm-password"
                type="password"
                className="dash-input"
                autoComplete="new-password"
                aria-invalid={Boolean(errors.confirm_password)}
                {...register('confirm_password')}
              />
            </div>
            {errors.current_password ? (
              <p
                role="alert"
                className="text-[13px] font-semibold text-[#a3123d]"
              >
                {errors.current_password.message}
              </p>
            ) : errors.new_password ? (
              <p
                role="alert"
                className="text-[13px] font-semibold text-[#a3123d]"
              >
                {errors.new_password.message}
              </p>
            ) : errors.confirm_password ? (
              <p
                role="alert"
                className="text-[13px] font-semibold text-[#a3123d]"
              >
                {errors.confirm_password.message}
              </p>
            ) : null}
            {error ? (
              <p
                role="alert"
                className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
              >
                {error}
              </p>
            ) : null}
            <button
              type="submit"
              className="dash-btn dash-btn--primary w-fit"
              disabled={changePassword.isPending}
            >
              {changePassword.isPending ? 'Changing…' : 'Change password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
