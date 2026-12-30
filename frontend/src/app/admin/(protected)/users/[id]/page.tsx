import { AdminUserDetailView } from '../../../_components/AdminUserDetailView';

export default async function AdminUserPage({
  params,
}: {
  readonly params: Promise<{ readonly id: string }>;
}) {
  const { id } = await params;
  return <AdminUserDetailView userId={id} />;
}
