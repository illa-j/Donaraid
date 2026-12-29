import type { MetadataRoute } from 'next';
import { buildAbsoluteUrl, getSiteUrl } from '@/shared/lib/site';

export default function robots(): MetadataRoute.Robots {
  const siteUrl = getSiteUrl();

  return {
    rules: [
      {
        userAgent: '*',
        allow: '/',
      },
    ],
    sitemap: buildAbsoluteUrl(siteUrl, '/sitemap.xml'),
    host: siteUrl,
  };
}
