import type { Metadata } from 'next';
import { buildPageMetadata } from '@/shared/lib/site';
import { AuthScreen } from '../_components/auth/AuthScreen';

export const metadata: Metadata = {
  ...buildPageMetadata({
    title: 'Sign up — Donaraid',
    description: 'Create your Donaraid account with Telegram or Google.',
    path: '/sign-up',
  }),
  robots: { index: false, follow: true },
};

export default function SignUpPage() {
  return <AuthScreen mode="sign-up" />;
}
