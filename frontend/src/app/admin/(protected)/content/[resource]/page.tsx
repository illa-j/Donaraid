import { notFound } from 'next/navigation';
import { AdminResourceView } from '../../../_components/AdminResourceView';
import {
  ADMIN_RESOURCES,
  type AdminResourceKey,
} from '../../../_lib/api/schemas';

export default async function AdminResourcePage({
  params,
}: {
  readonly params: Promise<{ readonly resource: string }>;
}) {
  const { resource } = await params;
  if (!(resource in ADMIN_RESOURCES)) notFound();
  return <AdminResourceView resource={resource as AdminResourceKey} />;
}
