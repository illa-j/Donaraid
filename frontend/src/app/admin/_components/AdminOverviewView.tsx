'use client';

import Link from 'next/link';
import { PageHeader } from '@/app/(dashboard)/_components/PageHeader';
import { useAdminMe, useAdminOverviewCounts } from '../_lib/api/queries';
import { ADMIN_RESOURCES } from '../_lib/api/schemas';

const COUNT_LINKS: Readonly<Record<string, string>> = {
  users: '/admin/users',
  characters: '/admin/content/characters',
  animations: '/admin/content/animations',
  collections: '/admin/content/collections',
  generations: '/admin/content/generations',
  'live-channels': '/admin/content/live-channels',
  overlays: '/admin/content/overlays',
  'live-triggers': '/admin/content/live-triggers',
  'live-events': '/admin/content/live-events',
  payments: '/admin/wallet',
  transactions: '/admin/wallet',
  wallets: '/admin/wallet',
};

export function AdminOverviewView() {
  const admin = useAdminMe().data;
  const overview = useAdminOverviewCounts();

  return (
    <div>
      <PageHeader
        eyebrow="Admin panel"
        title="Platform overview"
        description={`Signed in as ${admin?.username ?? 'admin'} (${admin?.is_owner ? 'owner' : 'moderator'}). Counts and records are loaded directly from the admin API.`}
      />

      {overview.error ? (
        <div
          role="alert"
          className="mb-5 flex flex-wrap items-center justify-between gap-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          <span>Could not load every overview count.</span>
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={() => void overview.refetch()}
          >
            Retry
          </button>
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Object.entries(overview.counts).map(([key, count]) => (
          <Link
            key={key}
            href={COUNT_LINKS[key] ?? '/admin'}
            className="dash-card block p-4 transition-transform hover:-translate-y-0.5"
          >
            <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
              {key.replace(/-/g, ' ')}
            </p>
            <p className="mt-3 text-[28px] leading-none font-extrabold text-ink">
              {overview.pending && count === null ? '…' : String(count ?? '—')}
            </p>
            <p className="mt-2 text-[12px] font-semibold text-ink/60">
              View records →
            </p>
          </Link>
        ))}
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <section className="dash-card p-5">
          <h2 className="text-[18px] font-extrabold text-ink">Quick actions</h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Jump into the most common moderation tasks.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Link href="/admin/users" className="dash-btn dash-btn--primary">
              Manage users
            </Link>
            <Link href="/admin/wallet" className="dash-btn dash-btn--secondary">
              Wallet & transactions
            </Link>
            {admin?.is_owner ? (
              <Link
                href="/admin/admins"
                className="dash-btn dash-btn--secondary"
              >
                Manage admins
              </Link>
            ) : null}
          </div>
        </section>
        <section className="dash-card p-5">
          <h2 className="text-[18px] font-extrabold text-ink">
            Content inventory
          </h2>
          <p className="mt-1 text-[13px] text-ink/60">
            Admin CRUD covers every creator workspace resource.
          </p>
          <ul className="mt-3 grid gap-1 text-[13px] font-semibold text-ink/70 sm:grid-cols-2">
            {Object.values(ADMIN_RESOURCES).map((resource) => (
              <li key={resource.key}>
                <Link
                  href={`/admin/content/${resource.key}`}
                  className="inline-flex min-h-[28px] items-center underline underline-offset-2 hover:text-ink"
                >
                  {resource.pluralLabel}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
