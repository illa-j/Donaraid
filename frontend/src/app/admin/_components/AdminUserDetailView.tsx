'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { InlineConfirm } from '@/app/(dashboard)/_components/InlineConfirm';
import { toApiErrorMessage } from '@/shared/api/client';
import { adminUserQueryOptions } from '../_lib/api/queries';
import {
  useDeleteUserMutation,
  useSetUserBlockedMutation,
  useUpdateUserProfileMutation,
} from '../_lib/api/mutations';
import { userUpdateSchema, type UserUpdateValues } from '../_lib/api/schemas';
export function AdminUserDetailView({ userId }: { readonly userId: string }) {
  const router = useRouter();
  const user = useQuery(adminUserQueryOptions(userId));
  const updateProfile = useUpdateUserProfileMutation();
  const blockUser = useSetUserBlockedMutation();
  const deleteUser = useDeleteUserMutation();
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<UserUpdateValues>({
    resolver: zodResolver(userUpdateSchema),
    defaultValues: {
      first_name: '',
      last_name: '',
      username: '',
      google_email: '',
      photo_url: '',
    },
  });

  useEffect(() => {
    if (!user.data) return;
    reset({
      first_name: user.data.first_name,
      last_name: user.data.last_name ?? '',
      username: user.data.username ?? '',
      google_email: user.data.google_email ?? '',
      photo_url: user.data.photo_url ?? '',
    });
  }, [reset, user.data]);

  if (user.isPending) {
    return (
      <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
        Loading user…
      </p>
    );
  }
  if (user.isError || !user.data) {
    return (
      <div role="alert" className="dash-card p-5 text-[14px] text-ink">
        Could not load this user.{' '}
        <Link href="/admin/users" className="font-bold underline">
          Back to users
        </Link>
      </div>
    );
  }
  const record = user.data;

  const onSubmit = async (values: UserUpdateValues) => {
    setStatus(null);
    setError(null);
    try {
      await updateProfile.mutateAsync({ id: userId, values });
      setStatus('User profile saved.');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  const onToggleBlocked = async () => {
    setStatus(null);
    setError(null);
    try {
      await blockUser.mutateAsync({
        id: userId,
        blocked: !record.is_blocked,
      });
      setStatus(record.is_blocked ? 'User unblocked.' : 'User blocked.');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  const onDelete = async () => {
    setStatus(null);
    setError(null);
    try {
      await deleteUser.mutateAsync(userId);
      router.replace('/admin/users');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Admin · User"
        title={`${record.first_name} ${record.last_name ?? ''}`.trim()}
        description={`User ID: ${record.id}`}
        actions={
          <Link href="/admin/users" className="dash-btn dash-btn--secondary">
            Back to users
          </Link>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
        <form
          onSubmit={handleSubmit(onSubmit)}
          className="dash-card p-5 sm:p-6"
          noValidate
        >
          <h2 className="text-[18px] font-extrabold text-ink">Profile</h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Update the user&apos;s display and contact fields.
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="admin-user-first-name" className="dash-label">
                First name <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-user-first-name"
                className="dash-input"
                aria-invalid={Boolean(errors.first_name)}
                {...register('first_name')}
              />
            </div>
            <div>
              <label htmlFor="admin-user-last-name" className="dash-label">
                Last name
              </label>
              <input
                id="admin-user-last-name"
                className="dash-input"
                {...register('last_name')}
              />
            </div>
            <div>
              <label htmlFor="admin-user-username" className="dash-label">
                Username
              </label>
              <input
                id="admin-user-username"
                className="dash-input"
                {...register('username')}
              />
            </div>
            <div>
              <label htmlFor="admin-user-google-email" className="dash-label">
                Google email
              </label>
              <input
                id="admin-user-google-email"
                type="email"
                className="dash-input"
                aria-invalid={Boolean(errors.google_email)}
                {...register('google_email')}
              />
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="admin-user-photo-url" className="dash-label">
                Photo URL
              </label>
              <input
                id="admin-user-photo-url"
                type="url"
                className="dash-input"
                aria-invalid={Boolean(errors.photo_url)}
                {...register('photo_url')}
              />
            </div>
          </div>
          {error ? (
            <p
              role="alert"
              className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
            >
              {error}
            </p>
          ) : null}
          {status ? (
            <p
              role="status"
              className="mt-4 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2 text-[13px] font-semibold text-[#065f46]"
            >
              {status}
            </p>
          ) : null}
          <button
            type="submit"
            className="dash-btn dash-btn--primary mt-5"
            disabled={updateProfile.isPending}
          >
            {updateProfile.isPending ? 'Saving…' : 'Save user'}
          </button>
        </form>

        <div className="flex flex-col gap-6">
          <section className="dash-card p-5">
            <h2 className="text-[18px] font-extrabold text-ink">Account</h2>
            <dl className="mt-3 flex flex-col gap-2 text-[13px]">
              <div>
                <dt className="font-bold text-ink/60">Status</dt>
                <dd className="mt-1">
                  <span
                    className={
                      record.is_blocked
                        ? 'dash-badge dash-badge--danger'
                        : 'dash-badge dash-badge--success'
                    }
                  >
                    {record.is_blocked ? 'Blocked' : 'Active'}
                  </span>
                </dd>
              </div>
              <div>
                <dt className="font-bold text-ink/60">Telegram ID</dt>
                <dd>{record.telegram_id ?? 'Not linked'}</dd>
              </div>
              <div>
                <dt className="font-bold text-ink/60">Google sub</dt>
                <dd className="break-all">
                  {record.google_sub ?? 'Not linked'}
                </dd>
              </div>
            </dl>
            <button
              type="button"
              className="dash-btn dash-btn--secondary mt-4 w-full"
              disabled={blockUser.isPending}
              onClick={() => void onToggleBlocked()}
            >
              {blockUser.isPending
                ? 'Updating…'
                : record.is_blocked
                  ? 'Unblock user'
                  : 'Block user'}
            </button>
          </section>
          <section className="dash-card border-[#c9184a] p-5">
            <h2 className="text-[18px] font-extrabold text-ink">Danger zone</h2>
            <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
              Deleting a user removes their account and owned records. This
              cannot be undone.
            </p>
            <div className="mt-4">
              <InlineConfirm
                label="Delete user"
                confirmLabel="Delete user permanently"
                disabled={deleteUser.isPending}
                onConfirm={() => void onDelete()}
              />
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
