import Link from 'next/link';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';

export function AnimationGeneratorEmptyState() {
  return (
    <div className="mt-4">
      <EmptyState
        icon="characters"
        title="Create a character first"
        description="Animations belong to a character. Generate a character, then come back to bring it to life."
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
  );
}
