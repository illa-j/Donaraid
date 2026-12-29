import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  SITE_URL_FALLBACK,
  buildAbsoluteUrl,
  getSiteUrl,
  normalizeSiteUrl,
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
