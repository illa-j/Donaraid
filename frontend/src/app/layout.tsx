import type { Metadata, Viewport } from 'next';
import localFont from 'next/font/local';
import type { ReactNode } from 'react';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  OG_IMAGE,
  SITE_DESCRIPTION,
  SITE_KEYWORDS,
  SITE_NAME,
  SITE_TITLE,
  SITE_TWITTER_HANDLE,
  SOCIAL_DESCRIPTION,
  buildAbsoluteUrl,
  getSiteUrl,
} from '@/shared/lib/site';
import { QueryProvider } from '@/shared/api/QueryProvider';
import './globals.css';

const pressStart2P = localFont({
  src: './fonts/press-start-2p-latin.woff2',
  variable: '--font-press-start-2p',
  display: 'swap',
  weight: '400',
  style: 'normal',
});

const manrope = localFont({
  src: './fonts/manrope-latin.woff2',
  variable: '--font-manrope',
  display: 'swap',
  weight: '200 800',
  style: 'normal',
});

export const metadata: Metadata = {
  metadataBase: new URL(getSiteUrl()),
  title: SITE_TITLE,
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  keywords: [...SITE_KEYWORDS],
  authors: [
    {
      name: AUTHOR_NAME,
      url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH),
    },
  ],
  creator: AUTHOR_NAME,
  publisher: SITE_NAME,
  icons: {
    icon: '/icons/icon-64.png',
    apple: '/icons/icon-192.png',
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    siteName: SITE_NAME,
    title: SITE_TITLE,
    description: SOCIAL_DESCRIPTION,
    images: [OG_IMAGE],
  },
  twitter: {
    card: 'summary_large_image',
    title: SITE_TITLE,
    description: SOCIAL_DESCRIPTION,
    images: [OG_IMAGE.url],
    ...(SITE_TWITTER_HANDLE
      ? { site: SITE_TWITTER_HANDLE, creator: SITE_TWITTER_HANDLE }
      : {}),
  },
};

export const viewport: Viewport = {
  themeColor: '#ffffff',
};

interface RootLayoutProps {
  readonly children: ReactNode;
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html
      lang="en"
      className={`${pressStart2P.variable} ${manrope.variable} h-full antialiased`}
    >
      <body className="min-h-full bg-paper font-sans text-ink">
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
