'use client';

import Link from 'next/link';
import { useUser } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PageHeader } from '../../../_components/PageHeader';

export function OverviewHeader() {
  const user = useUser();
  return (
    <PageHeader
      title={`Welcome back, ${user.first_name}.`}
      description="Pick up your characters, check generation jobs, review live triggers and keep your wallet ready for the next stream."
      actions={
        <>
          <Link
            href="/dashboard/characters/new"
            className="dash-btn dash-btn--primary"
          >
            <DashIcon name="plus" size={16} />
            New character
          </Link>
          <Link
            href="/dashboard/animations"
            className="dash-btn dash-btn--secondary"
          >
            <DashIcon name="animations" size={16} />
            Generate animation
          </Link>
        </>
      }
    />
  );
}
