import type { ReactNode } from 'react';
import { AdminAuthGate } from '../_components/AdminAuthGate';
import { AdminShell } from '../_components/AdminShell';

export default function AdminProtectedLayout({
  children,
}: {
  readonly children: ReactNode;
}) {
  return (
    <AdminAuthGate>
      <AdminShell>{children}</AdminShell>
    </AdminAuthGate>
  );
}
