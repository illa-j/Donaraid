import { notFound } from 'next/navigation';
import { AdminResourceDetailView } from '../../../../_components/AdminResourceDetailView';
import {
  ADMIN_RESOURCES,
  type AdminResourceKey,
} from '../../../../_lib/api/schemas';

export default async function AdminResourceDetailPage({
  params,
}: {
  readonly params: Promise<{
    readonly resource: string;
    readonly id: string;
  }>;
}) {
  const { resource, id } = await params;
  if (!(resource in ADMIN_RESOURCES)) notFound();
  return (
    <AdminResourceDetailView
      resource={resource as AdminResourceKey}
      recordId={id}
    />
  );
}
