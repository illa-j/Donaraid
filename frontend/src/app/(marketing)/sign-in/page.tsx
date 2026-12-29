import type { Metadata } from 'next';
import { buildPageMetadata } from '@/shared/lib/site';
import { AuthScreen } from '../_components/auth/AuthScreen';

export const metadata: Metadata = {
  ...buildPageMetadata({
    title: 'Sign in — Donaraid',
    description: 'Sign in to Donaraid with Telegram or Google.',
    path: '/sign-in',
  }),
  robots: { index: false, follow: true },
};

export default function SignInPage() {
  return <AuthScreen mode="sign-in" />;
}
