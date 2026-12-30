'use client';

import Link from 'next/link';
import { DashIcon } from '../../../_components/DashIcon';
import { PageHeader } from '../../../_components/PageHeader';
import { NewCharacterForm } from './_components/NewCharacterForm';
import { NewCharacterSidebar } from './_components/NewCharacterSidebar';

export default function NewCharacterPage() {
  return (
    <div>
      <div className="mb-4">
        <Link
          href="/dashboard/characters"
          className="dash-btn dash-btn--ghost dash-btn--sm -ml-2"
        >
          <DashIcon name="arrow-left" size={15} />
          Back to characters
        </Link>
      </div>
      <PageHeader
        eyebrow="New character"
        title="Generate a 3D character"
        description="Upload a clear reference photo and describe the character you want. The job starts right away and you can watch its status in Generations."
      />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <NewCharacterForm />
        <NewCharacterSidebar />
      </div>
    </div>
  );
}
