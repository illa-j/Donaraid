export const SITE_NAME = 'Donaraid';
export const SITE_URL_FALLBACK = 'https://donadroid.cc';
export const SUPPORT_EMAIL = 'support@donadroid.cc';
export const AUTHOR_NAME = 'illa-j';
export const AUTHOR_ROLE = 'Founder & Developer';
export const AUTHOR_PATH = '/author/illa-j';
export const SITE_PUBLISHED_DATE = '2026-12-29';
export const SITE_UPDATED_DATE = '2026-12-29';
export const SITE_PUBLISHED_LABEL = 'December 29, 2026';
export const SITE_UPDATED_LABEL = 'December 29, 2026';
export const SITE_TITLE = 'Donaraid — 3D AI Live Streamer for TikTok & YouTube';
export const SITE_DESCRIPTION =
  '3D AI characters that go live on TikTok & YouTube, perform animations for gifts and stream 24/7. Generate your own. Pay as you go.';
export const SOCIAL_DESCRIPTION = SITE_DESCRIPTION;
export const SITE_KEYWORDS: readonly string[] = [
  'AI live streamer',
  'TikTok Live',
  'YouTube Live',
  '3D AI characters',
  'AI avatar',
  'live streaming',
  'gift animations',
  'AI animations',
  '24/7 stream',
  'pay as you go',
];
export const OG_IMAGE = {
  url: '/og-image.jpg',
  width: 1200,
  height: 630,
  type: 'image/jpeg',
  alt: 'Donaraid — AI live streamer for TikTok Live and YouTube Live',
} as const;

export interface SocialProfile {
  readonly label: string;
  /** Add the real profile URL here when the account is live. */
  readonly href: string | null;
}

/** Add the X/Twitter handle (e.g. '@donadroid') once the account exists. */
export const SITE_TWITTER_HANDLE: string | null = null;

/** Placeholders until the social accounts are created. */
export const SOCIAL_PROFILES: readonly SocialProfile[] = [
  { label: 'TikTok', href: null },
  { label: 'YouTube', href: null },
  { label: 'X', href: null },
  { label: 'Discord', href: null },
];

export function normalizeSiteUrl(value: string): string {
  let url = value.trim().replace(/\/+$/, '');
  if (!url) return '';

  if (!/^https?:\/\//i.test(url)) {
    url = `https://${url}`;
  }
  return url;
}

export function getSiteUrl(): string {
  return (
    normalizeSiteUrl(process.env.NEXT_PUBLIC_SITE_URL ?? '') ||
    SITE_URL_FALLBACK
  );
}

export function buildAbsoluteUrl(siteUrl: string, path: string): string {
  return new URL(path, `${siteUrl.replace(/\/+$/, '')}/`).toString();
}

export interface PageMetadataOptions {
  readonly title: string;
  readonly description: string;
  readonly path: string;
  readonly authors?: readonly { readonly name: string; readonly url: string }[];
}

export function buildPageMetadata({
  title,
  description,
  path,
  authors,
}: PageMetadataOptions) {
  const siteUrl = getSiteUrl();
  const url = buildAbsoluteUrl(siteUrl, path);
  const image = { ...OG_IMAGE, url: buildAbsoluteUrl(siteUrl, OG_IMAGE.url) };

  return {
    title,
    description,
    ...(authors ? { authors: [...authors] } : {}),
    alternates: { canonical: url },
    openGraph: {
      type: 'website' as const,
      locale: 'en_US',
      siteName: SITE_NAME,
      url,
      title,
      description,
      images: [image],
    },
    twitter: {
      card: 'summary_large_image' as const,
      title,
      description,
      images: [image.url],
      ...(SITE_TWITTER_HANDLE
        ? { site: SITE_TWITTER_HANDLE, creator: SITE_TWITTER_HANDLE }
        : {}),
    },
  };
}
