import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  SITE_URL_FALLBACK,
  buildAbsoluteUrl,
  buildBreadcrumbJsonLd,
  buildFaqPageJsonLd,
  getSiteUrl,
  normalizeSiteUrl,
  serializeJsonLd,
} from './site';

describe('site url helpers', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('normalizes bare hosts and strips trailing slashes', () => {
    expect(normalizeSiteUrl('donaraid.com/')).toBe('https://donaraid.com');
    expect(normalizeSiteUrl(' https://donaraid.com/// ')).toBe(
      'https://donaraid.com',
    );
    expect(normalizeSiteUrl('')).toBe('');
  });

  it('falls back to the production domain when NEXT_PUBLIC_SITE_URL is unset', () => {
    vi.stubEnv('NEXT_PUBLIC_SITE_URL', '');
    expect(getSiteUrl()).toBe(SITE_URL_FALLBACK);
    expect(getSiteUrl()).toBe('https://donadroid.cc');
  });

  it('builds absolute urls from a normalized site root', () => {
    vi.stubEnv('NEXT_PUBLIC_SITE_URL', 'donaraid.com');
    expect(getSiteUrl()).toBe('https://donaraid.com');
    expect(buildAbsoluteUrl(getSiteUrl(), '/og-image.jpg')).toBe(
      'https://donaraid.com/og-image.jpg',
    );
  });
});

describe('structured data helpers', () => {
  it('escapes script-breaking characters in JSON-LD', () => {
    const serialized = serializeJsonLd({
      text: '</script><script>alert(1)</script>\u2028\u2029',
    });
    expect(serialized).not.toContain('</script>');
    expect(serialized).toContain('\\u003c/script');
    expect(serialized).toContain('\\u2028');
    expect(JSON.parse(serialized)).toEqual({
      text: '</script><script>alert(1)</script>\u2028\u2029',
    });
  });

  it('builds breadcrumb and FAQ structured data', () => {
    expect(
      buildBreadcrumbJsonLd('https://donadroid.cc', [
        { name: 'Home', path: '/' },
        { name: 'About', path: '/about' },
      ]),
    ).toEqual({
      '@context': 'https://schema.org',
      '@type': 'BreadcrumbList',
      itemListElement: [
        {
          '@type': 'ListItem',
          position: 1,
          name: 'Home',
          item: 'https://donadroid.cc/',
        },
        {
          '@type': 'ListItem',
          position: 2,
          name: 'About',
          item: 'https://donadroid.cc/about',
        },
      ],
    });
    expect(
      buildFaqPageJsonLd([{ question: 'What is it?', answer: 'A streamer.' }]),
    ).toEqual({
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: [
        {
          '@type': 'Question',
          name: 'What is it?',
          acceptedAnswer: {
            '@type': 'Answer',
            text: 'A streamer.',
          },
        },
      ],
    });
  });
});
