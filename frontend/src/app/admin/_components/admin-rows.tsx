'use client';

import { memo } from 'react';
import Link from 'next/link';
import { formatDate } from '@/app/(dashboard)/_lib/format';
import type { UserDto } from '@/app/(dashboard)/_lib/api/schemas';
import type { AdminRecord, AdminResourceConfig } from '../_lib/api/schemas';
import { formatAdminValue } from '../_lib/format';

function AdminUserMobileRowInner({ user }: { readonly user: UserDto }) {
  return (
    <li className="dash-card p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="font-extrabold text-ink">
          {user.first_name} {user.last_name ?? ''}
        </p>
        <span
          className={
            user.is_blocked
              ? 'dash-badge dash-badge--danger'
              : 'dash-badge dash-badge--success'
          }
        >
          {user.is_blocked ? 'Blocked' : 'Active'}
        </span>
      </div>
      <p className="mt-1 text-[12px] break-all text-ink/65">
        {user.username ? `@${user.username}` : 'No username'} · {user.id}
      </p>
      <p className="mt-1 text-[12px] text-ink/65">
        Telegram: {user.telegram_id ?? '—'} · Google: {user.google_email ?? '—'}
      </p>
      <Link
        href={`/admin/users/${user.id}`}
        className="dash-btn dash-btn--secondary dash-btn--sm mt-3"
      >
        View user
      </Link>
    </li>
  );
}

export const AdminUserMobileRow = memo(AdminUserMobileRowInner);

function AdminUserTableRowInner({ user }: { readonly user: UserDto }) {
  return (
    <tr>
      <td className="font-extrabold text-ink">
        {user.first_name} {user.last_name ?? ''}
        <span className="mt-0.5 block font-mono text-[11px] font-normal text-ink/60">
          {user.id}
        </span>
      </td>
      <td>{user.username ? `@${user.username}` : '—'}</td>
      <td>{user.telegram_id ?? '—'}</td>
      <td className="break-all">{user.google_email ?? '—'}</td>
      <td>
        <span
          className={
            user.is_blocked
              ? 'dash-badge dash-badge--danger'
              : 'dash-badge dash-badge--success'
          }
        >
          {user.is_blocked ? 'Blocked' : 'Active'}
        </span>
      </td>
      <td>{formatDate(user.created_at ?? null)}</td>
      <td>
        <Link
          href={`/admin/users/${user.id}`}
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          View user
        </Link>
      </td>
    </tr>
  );
}

export const AdminUserTableRow = memo(AdminUserTableRowInner);

function AdminResourceMobileRowInner({
  record,
  config,
}: {
  readonly record: AdminRecord;
  readonly config: AdminResourceConfig;
}) {
  const title = formatAdminValue(record[config.titleField] ?? record.id);
  return (
    <li className="dash-card min-w-0 p-4">
      <p className="font-extrabold break-words text-ink">{title}</p>
      <p className="mt-0.5 font-mono text-[11px] break-all text-ink/60">
        {record.id}
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-2 text-[12px]">
        {config.columns.slice(0, 4).map((column) => (
          <div key={column.key} className="min-w-0">
            <dt className="font-bold text-ink/60">{column.label}</dt>
            <dd className="break-words text-ink">
              {formatAdminValue(record[column.key])}
            </dd>
          </div>
        ))}
      </dl>
      <Link
        href={`/admin/content/${config.key}/${record.id}`}
        className="dash-btn dash-btn--secondary dash-btn--sm mt-3"
      >
        View record
      </Link>
    </li>
  );
}

export const AdminResourceMobileRow = memo(AdminResourceMobileRowInner);

function AdminResourceTableRowInner({
  record,
  config,
}: {
  readonly record: AdminRecord;
  readonly config: AdminResourceConfig;
}) {
  return (
    <tr>
      {config.columns.map((column) => (
        <td key={column.key} className="max-w-[280px] break-words">
          {formatAdminValue(record[column.key])}
        </td>
      ))}
      <td>
        <Link
          href={`/admin/content/${config.key}/${record.id}`}
          className="dash-btn dash-btn--secondary dash-btn--sm"
        >
          View
        </Link>
      </td>
    </tr>
  );
}

export const AdminResourceTableRow = memo(AdminResourceTableRowInner);
