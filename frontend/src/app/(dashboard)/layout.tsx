import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { DashboardAuthGate } from './_components/DashboardAuthGate';
import { DashboardShell } from './_components/DashboardShell';
import { DashboardRuntimeProvider } from './_lib/DashboardRuntimeProvider';
import './dashboard.css';

export const metadata: Metadata = {
  title: 'Creator dashboard — Donaraid',
  description:
    'Manage your Donaraid characters, animations, collections and credits.',
  robots: { index: false, follow: false },
};

export default function DashboardLayout({
  children,
}: {
  readonly children: ReactNode;
}) {
  return (
    <DashboardAuthGate>
      <DashboardRuntimeProvider>
        <DashboardShell>{children}</DashboardShell>
      </DashboardRuntimeProvider>
    </DashboardAuthGate>
  );
}
