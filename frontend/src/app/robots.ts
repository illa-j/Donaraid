import type { MetadataRoute } from 'next';
import { buildAbsoluteUrl, getSiteUrl } from '@/shared/lib/site';

export default function robots(): MetadataRoute.Robots {
  const siteUrl = getSiteUrl();

  return {
    rules: [
      {
        userAgent: '*',
        allow: '/',
        disallow: ['/api/', '/dashboard', '/overlay', '/admin'],
      },
    ],
    sitemap: buildAbsoluteUrl(siteUrl, '/sitemap.xml'),
    host: siteUrl,
  };
}
