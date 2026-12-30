'use client';

import { useHydrated, useUser } from '../../_lib/selectors';
import { AccountCard } from './_components/AccountCard';
import { ProfileForm } from './_components/ProfileForm';
import { ProvidersCard } from './_components/ProvidersCard';
import { PageHeader } from '../../_components/PageHeader';

export default function SettingsPage() {
  const hydrated = useHydrated();
  const user = useUser();

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading settings…
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Manage your creator profile and linked sign-in methods."
      />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.08fr)_minmax(0,0.92fr)]">
        <ProfileForm key={user.id} />
        <div className="flex flex-col gap-6">
          <ProvidersCard />
          <AccountCard createdAt={user.created_at} />
        </div>
      </div>
    </div>
  );
}
