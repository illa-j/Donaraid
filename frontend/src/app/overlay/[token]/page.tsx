import type { Metadata } from 'next';
import { OverlayView } from './OverlayView';
import '../_components/overlay-scene.css';

export const instant = false;

export const metadata: Metadata = {
  title: 'Live overlay — Donaraid',
  description: 'OBS browser source for Donaraid live triggers.',
  robots: { index: false, follow: false },
};

export default async function OverlayPage({
  params,
}: {
  readonly params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return <OverlayView token={token} />;
}
