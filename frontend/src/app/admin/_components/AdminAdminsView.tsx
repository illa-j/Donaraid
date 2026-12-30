'use client';

import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { InlineConfirm } from '@/app/(dashboard)/_components/InlineConfirm';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  adminAdminsCountQueryOptions,
  adminAdminsQueryOptions,
  useAdminMe,
} from '../_lib/api/queries';
import {
  useCreateAdminMutation,
  useDeleteAdminMutation,
  useUpdateAdminMutation,
} from '../_lib/api/mutations';
import type { AdminDto } from '../_lib/api/schemas';

export function AdminAdminsView() {
  const me = useAdminMe().data;
  const admins = useQuery(adminAdminsQueryOptions);
  const count = useQuery(adminAdminsCountQueryOptions);
  const createAdmin = useCreateAdminMutation();
  const updateAdmin = useUpdateAdminMutation();
  const deleteAdmin = useDeleteAdminMutation();
  const [editing, setEditing] = useState<AdminDto | null>(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [isOwner, setIsOwner] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!me?.is_owner) {
    return (
      <div className="dash-card p-6">
        <PageHeader
          eyebrow="Admin"
          title="Admins"
          description="Managing administrator accounts is restricted to owner admins."
        />
        <p role="alert" className="text-[14px] font-semibold text-ink/70">
          Owner access is required to manage admins.
        </p>
      </div>
    );
  }

  const resetForm = () => {
    setEditing(null);
    setUsername('');
    setPassword('');
    setIsOwner(false);
    setError(null);
  };

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setStatus(null);
    setError(null);
    const trimmed = username.trim();
    if (trimmed.length < 2) {
      setError('Username must be at least 2 characters.');
      return;
    }
    if (!editing && password.length < 8) {
      setError('Password must contain at least 8 characters.');
      return;
    }
    try {
      if (editing) {
        await updateAdmin.mutateAsync({
          id: editing.id,
          patch: {
            username: trimmed,
            is_owner: isOwner,
            ...(password ? { password } : {}),
          },
        });
        setStatus(`Admin “${trimmed}” saved.`);
      } else {
        await createAdmin.mutateAsync({
          username: trimmed,
          password,
          is_owner: isOwner,
        });
        setStatus(`Admin “${trimmed}” created.`);
      }
      resetForm();
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  const onDelete = async (admin: AdminDto) => {
    setStatus(null);
    setError(null);
    try {
      await deleteAdmin.mutateAsync(admin.id);
      if (editing?.id === admin.id) resetForm();
      setStatus(`Admin “${admin.username}” deleted.`);
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Admin · Access"
        title="Administrators"
        description="Owner-only management of admin accounts and roles. Moderators cannot access this section."
        actions={
          <span className="dash-badge dash-badge--neutral">
            {count.data ?? admins.data?.length ?? 0} admins
          </span>
        }
      />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <form onSubmit={onSubmit} className="dash-card p-5 sm:p-6" noValidate>
          <h2 className="text-[18px] font-extrabold text-ink">
            {editing ? `Edit ${editing.username}` : 'Create admin'}
          </h2>
          <div className="mt-4 flex flex-col gap-4">
            <div>
              <label htmlFor="admin-form-username" className="dash-label">
                Username <span aria-hidden="true">*</span>
              </label>
              <input
                id="admin-form-username"
                className="dash-input"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="off"
              />
            </div>
            <div>
              <label htmlFor="admin-form-password" className="dash-label">
                {editing ? 'New password (optional)' : 'Password'}
                {!editing ? <span aria-hidden="true"> *</span> : null}
              </label>
              <input
                id="admin-form-password"
                type="password"
                className="dash-input"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="new-password"
                placeholder={
                  editing
                    ? 'Leave blank to keep current password'
                    : '8+ chars, upper/lower/digit'
                }
              />
            </div>
            <label className="flex items-center gap-2 text-[13px] font-bold text-ink">
              <input
                type="checkbox"
                checked={isOwner}
                onChange={(event) => setIsOwner(event.target.checked)}
                className="h-4 w-4 accent-[#0b1324]"
              />
              Owner — can manage admins and adjust wallets
            </label>
            {error ? (
              <p
                role="alert"
                className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
              >
                {error}
              </p>
            ) : null}
            {status ? (
              <p
                role="status"
                className="border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2 text-[13px] font-semibold text-[#065f46]"
              >
                {status}
              </p>
            ) : null}
            <div className="flex flex-wrap gap-2">
              <button
                type="submit"
                className="dash-btn dash-btn--primary"
                disabled={createAdmin.isPending || updateAdmin.isPending}
              >
                {editing ? 'Save changes' : 'Create admin'}
              </button>
              {editing ? (
                <button
                  type="button"
                  className="dash-btn dash-btn--secondary"
                  onClick={resetForm}
                >
                  Cancel edit
                </button>
              ) : null}
            </div>
          </div>
        </form>

        <section>
          <h2 className="sr-only">Admin list</h2>
          {admins.isPending ? (
            <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
              Loading admins…
            </p>
          ) : admins.isError ? (
            <p role="alert" className="dash-card p-5 text-[14px] text-ink">
              Could not load admins.
            </p>
          ) : (
            <ul className="flex list-none flex-col gap-3">
              {(admins.data ?? []).map((admin) => (
                <li key={admin.id} className="dash-card p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-extrabold text-ink">
                        {admin.username}
                      </p>
                      <p className="mt-0.5 font-mono text-[11px] break-all text-ink/60">
                        {admin.id}
                      </p>
                    </div>
                    <span
                      className={
                        admin.is_owner
                          ? 'dash-badge dash-badge--active'
                          : 'dash-badge dash-badge--neutral'
                      }
                    >
                      {admin.is_owner ? 'Owner' : 'Moderator'}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      className="dash-btn dash-btn--secondary dash-btn--sm"
                      onClick={() => {
                        setEditing(admin);
                        setUsername(admin.username);
                        setPassword('');
                        setIsOwner(admin.is_owner);
                        setStatus(null);
                        setError(null);
                      }}
                    >
                      Edit
                    </button>
                    <InlineConfirm
                      label="Delete"
                      confirmLabel="Delete admin"
                      disabled={admin.id === me.id || deleteAdmin.isPending}
                      onConfirm={() => void onDelete(admin)}
                    />
                    {admin.id === me.id ? (
                      <span className="text-[12px] font-semibold text-ink/60">
                        Current account
                      </span>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
