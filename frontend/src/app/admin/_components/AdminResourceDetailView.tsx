'use client';

import Link from 'next/link';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { InlineConfirm } from '@/app/(dashboard)/_components/InlineConfirm';
import { toApiErrorMessage } from '@/shared/api/client';
import { adminResourceDetailQueryOptions } from '../_lib/api/queries';
import { useDeleteResourceMutation } from '../_lib/api/mutations';
import { ADMIN_RESOURCES, type AdminResourceKey } from '../_lib/api/schemas';
import { formatAdminValue } from '../_lib/format';

export function AdminResourceDetailView({
  resource,
  recordId,
}: {
  readonly resource: AdminResourceKey;
  readonly recordId: string;
}) {
  const config = ADMIN_RESOURCES[resource];
  const detail = useQuery(adminResourceDetailQueryOptions(resource, recordId));

  if (detail.isPending) {
    return (
      <p className="dash-card p-5 text-[14px] font-semibold text-ink/60">
        Loading record…
      </p>
    );
  }
  if (detail.isError || !detail.data) {
    return (
      <div role="alert" className="dash-card p-5 text-[14px] text-ink">
        Could not load this record.{' '}
        <Link
          href={`/admin/content/${resource}`}
          className="font-bold underline"
        >
          Back to {config.pluralLabel}
        </Link>
      </div>
    );
  }
  const record = detail.data;

  return (
    <div>
      <PageHeader
        eyebrow={`Admin · ${config.label}`}
        title={formatAdminValue(record[config.titleField] ?? record.id)}
        description={`Record ID: ${record.id}`}
        actions={
          <Link
            href={`/admin/content/${resource}`}
            className="dash-btn dash-btn--secondary"
          >
            Back to {config.pluralLabel}
          </Link>
        }
      />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
        <section className="dash-card p-5">
          <h2 className="text-[18px] font-extrabold text-ink">Fields</h2>
          <dl className="mt-4 flex flex-col gap-3 text-[13px]">
            {Object.entries(record).map(([key, value]) => (
              <div
                key={key}
                className="border-b-2 border-dashed border-ink/10 pb-3 last:border-0 last:pb-0"
              >
                <dt className="font-mono text-[11px] font-bold text-ink/60">
                  {key}
                </dt>
                <dd className="mt-1 break-words whitespace-pre-wrap text-ink">
                  {formatAdminValue(value)}
                </dd>
              </div>
            ))}
          </dl>
        </section>
        {config.readOnly ? (
          <section className="dash-card p-5">
            <h2 className="text-[18px] font-extrabold text-ink">
              Read-only resource
            </h2>
            <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
              {config.pluralLabel} cannot be modified or deleted through the
              admin API. This record is available for inspection only.
            </p>
          </section>
        ) : (
          <AdminResourceDangerZone
            resource={resource}
            recordId={recordId}
            label={config.label}
          />
        )}
      </div>
    </div>
  );
}

function AdminResourceDangerZone({
  resource,
  recordId,
  label,
}: {
  readonly resource: AdminResourceKey;
  readonly recordId: string;
  readonly label: string;
}) {
  const router = useRouter();
  const remove = useDeleteResourceMutation(resource);
  const [error, setError] = useState<string | null>(null);

  const onDelete = async () => {
    setError(null);
    try {
      await remove.mutateAsync(recordId);
      router.replace(`/admin/content/${resource}`);
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <section className="dash-card border-[#c9184a] p-5">
      <h2 className="text-[18px] font-extrabold text-ink">Danger zone</h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/65">
        Permanently delete this {label.toLowerCase()} through the admin API.
        Related records may also be removed by backend cascade rules.
      </p>
      {error ? (
        <p
          role="alert"
          className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}
      <div className="mt-4">
        <InlineConfirm
          label={`Delete ${label.toLowerCase()}`}
          confirmLabel="Delete permanently"
          disabled={remove.isPending}
          onConfirm={() => void onDelete()}
        />
      </div>
    </section>
  );
}
