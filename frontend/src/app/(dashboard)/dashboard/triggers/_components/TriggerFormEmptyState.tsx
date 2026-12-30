'use client';

import Link from 'next/link';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function TriggerFormEmptyState() {
  return (
    <div className="dash-card p-5">
      <h2 className="text-[18px] font-extrabold text-ink">New trigger</h2>
      <div className="mt-4">
        <EmptyState
          icon="characters"
          title="Create a character first"
          description="Triggers are attached to a character, so start by generating one from a photo."
          action={
            <Link
              href="/dashboard/characters/new"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="plus" size={15} />
              New character
            </Link>
          }
        />
      </div>
    </div>
  );
}
