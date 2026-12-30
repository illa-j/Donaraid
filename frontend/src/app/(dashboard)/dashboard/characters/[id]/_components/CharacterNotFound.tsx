import Link from 'next/link';
import { DashIcon } from '../../../../_components/DashIcon';
import { EmptyState } from '../../../../_components/EmptyState';
import { PageHeader } from '../../../../_components/PageHeader';

export function CharacterNotFound() {
  return (
    <div>
      <PageHeader
        eyebrow="Character"
        title="Character not found"
        description="This character may have been deleted, or the link is out of date."
        actions={
          <Link
            href="/dashboard/characters"
            className="dash-btn dash-btn--secondary"
          >
            <DashIcon name="arrow-left" size={15} />
            Back to characters
          </Link>
        }
      />
      <div className="dash-card p-5">
        <EmptyState
          icon="characters"
          title="Nothing here"
          description="Pick another character from your cast or create a new one."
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
