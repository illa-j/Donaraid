'use client';

import { useDeferredValue, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { EmptyState } from '@/app/(dashboard)/_components/EmptyState';
import {
  adminUsersCountQueryOptions,
  adminUsersQueryOptions,
} from '../_lib/api/queries';
import { AdminUserMobileRow, AdminUserTableRow } from './admin-rows';

export function AdminUsersView() {
  const users = useQuery(adminUsersQueryOptions);
  const count = useQuery(adminUsersCountQueryOptions);
  const [search, setSearch] = useState('');
  const deferredSearch = useDeferredValue(search);

  const searchableUsers = useMemo(
    () =>
      (users.data ?? []).map((user) => {
        const fullName = `${user.first_name} ${user.last_name ?? ''}`.trim();
        return {
          user,
          haystack: [
            user.id,
            fullName,
            user.first_name,
            user.last_name ?? '',
            user.username ?? '',
            user.google_email ?? '',
            String(user.telegram_id ?? ''),
          ]
            .join('\n')
            .toLowerCase(),
        };
      }),
    [users.data],
  );

  const filtered = useMemo(() => {
    const needle = deferredSearch.trim().toLowerCase();
    if (!needle) return users.data ?? [];
    return searchableUsers
      .filter((entry) => entry.haystack.includes(needle))
      .map((entry) => entry.user);
  }, [deferredSearch, searchableUsers, users.data]);

  return (
    <div>
      <PageHeader
        eyebrow="Admin · Users"
        title="Users"
        description="Search creator accounts, open a user to edit profile fields, block access or delete the account."
        actions={
          <span className="dash-badge dash-badge--neutral">
            {count.data ?? users.data?.length ?? 0} total
          </span>
        }
      />

      <div className="dash-card mb-5 p-4">
        <label htmlFor="admin-users-search" className="dash-label">
          Search users
        </label>
        <input
          id="admin-users-search"
          type="search"
          className="dash-input max-w-[480px]"
          placeholder="Name, username, email, Telegram ID or UUID"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </div>

      {users.isPending ? (
        <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
          Loading users…
        </p>
      ) : users.isError ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          <span>Could not load users from the API.</span>
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={() => void users.refetch()}
          >
            Retry
          </button>
        </div>
      ) : filtered.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="characters"
            title="No users match"
            description="Try a different search term or clear the search field."
          />
        </div>
      ) : (
        <>
          <ul className="flex list-none flex-col gap-3 md:hidden">
            {filtered.map((user) => (
              <AdminUserMobileRow key={user.id} user={user} />
            ))}
          </ul>
          <div className="dash-card hidden overflow-x-auto md:block">
            <table className="dash-table min-w-[760px]">
              <caption className="sr-only">Creator users</caption>
              <thead>
                <tr>
                  <th scope="col">User</th>
                  <th scope="col">Username</th>
                  <th scope="col">Telegram</th>
                  <th scope="col">Google</th>
                  <th scope="col">Status</th>
                  <th scope="col">Registered</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((user) => (
                  <AdminUserTableRow key={user.id} user={user} />
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
