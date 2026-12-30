import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import '@/app/(dashboard)/dashboard.css';

export const metadata: Metadata = {
  title: 'Admin panel — Donaraid',
  description: 'Private Donaraid administration panel.',
  robots: { index: false, follow: false },
};

export default function AdminRootLayout({
  children,
}: {
  readonly children: ReactNode;
}) {
  return children;
}
