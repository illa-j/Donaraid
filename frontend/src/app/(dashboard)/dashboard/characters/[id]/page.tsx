import type { Metadata } from 'next';
import { CharacterDetailView } from './CharacterDetailView';

export const instant = false;

export const metadata: Metadata = {
  title: 'Character — Donaraid Dashboard',
  robots: { index: false, follow: false },
};

export default async function CharacterDetailPage({
  params,
}: {
  readonly params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <CharacterDetailView id={id} />;
}
