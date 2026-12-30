'use client';

import { useDeferredValue, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { EmptyState } from '@/app/(dashboard)/_components/EmptyState';
import {
  adminResourceCountQueryOptions,
  adminResourceListQueryOptions,
} from '../_lib/api/queries';
import { ADMIN_RESOURCES, type AdminResourceKey } from '../_lib/api/schemas';
import { formatAdminValue } from '../_lib/format';
import { AdminResourceMobileRow, AdminResourceTableRow } from './admin-rows';

export function AdminResourceView({
  resource,
}: {
  readonly resource: AdminResourceKey;
}) {
  const config = ADMIN_RESOURCES[resource];
  const [search, setSearch] = useState('');
  const deferredSearch = useDeferredValue(search);
  const list = useQuery(adminResourceListQueryOptions(resource));
  const count = useQuery(adminResourceCountQueryOptions(resource));

  const searchableRows = useMemo(
    () =>
      (list.data ?? []).map((record) => ({
        record,
        haystack: config.searchFields
          .map((field) => formatAdminValue(record[field]).toLowerCase())
          .join('\n'),
      })),
    [config.searchFields, list.data],
  );

  const filtered = useMemo(() => {
    const needle = deferredSearch.trim().toLowerCase();
    if (!needle) return list.data ?? [];
    return searchableRows
      .filter((entry) => entry.haystack.includes(needle))
      .map((entry) => entry.record);
  }, [deferredSearch, list.data, searchableRows]);

  return (
    <div>
      <PageHeader
        eyebrow="Admin · Content"
        title={config.pluralLabel}
        description={
          config.readOnly
            ? `Browse ${config.pluralLabel.toLowerCase()} across every creator workspace. This resource is read-only.`
            : `Browse and remove ${config.pluralLabel.toLowerCase()} across every creator workspace. Open a record to inspect all fields.`
        }
        actions={
          <span className="flex flex-wrap items-center gap-2">
            {config.readOnly ? (
              <span className="dash-badge dash-badge--neutral">Read-only</span>
            ) : null}
            <span className="dash-badge dash-badge--neutral">
              {count.data ?? list.data?.length ?? 0} total
            </span>
          </span>
        }
      />

      <div className="dash-card mb-5 p-4">
        <label htmlFor={`admin-${resource}-search`} className="dash-label">
          Search {config.pluralLabel.toLowerCase()}
        </label>
        <input
          id={`admin-${resource}-search`}
          type="search"
          className="dash-input max-w-[480px]"
          placeholder={`Filter by ${config.searchFields.join(', ')}`}
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </div>

      {list.isPending ? (
        <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
          Loading {config.pluralLabel.toLowerCase()}…
        </p>
      ) : list.isError ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          <span>Could not load {config.pluralLabel.toLowerCase()}.</span>
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={() => void list.refetch()}
          >
            Retry
          </button>
        </div>
      ) : filtered.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="spark"
            title={`No ${config.pluralLabel.toLowerCase()} match`}
            description="Try a different search query or clear the filter."
          />
        </div>
      ) : (
        <>
          <ul className="flex list-none flex-col gap-3 md:hidden">
            {filtered.map((record) => (
              <AdminResourceMobileRow
                key={record.id}
                record={record}
                config={config}
              />
            ))}
          </ul>
          <div className="dash-card hidden overflow-x-auto md:block">
            <table className="dash-table min-w-[760px]">
              <caption className="sr-only">{config.pluralLabel}</caption>
              <thead>
                <tr>
                  {config.columns.map((column) => (
                    <th key={column.key} scope="col">
                      {column.label}
                    </th>
                  ))}
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((record) => (
                  <AdminResourceTableRow
                    key={record.id}
                    record={record}
                    config={config}
                  />
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
