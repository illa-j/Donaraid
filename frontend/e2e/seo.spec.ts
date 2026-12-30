import { expect, test } from '@playwright/test';

type JsonLdNode = Record<string, unknown> & {
  readonly '@type'?: string | readonly string[];
  readonly mainEntity?: readonly unknown[];
};

function flattenJsonLd(value: unknown): JsonLdNode[] {
  if (Array.isArray(value)) return value.flatMap(flattenJsonLd);
  if (value && typeof value === 'object') return [value as JsonLdNode];
  return [];
}

async function readJsonLd(page: import('@playwright/test').Page) {
  const scripts = await page
    .locator('script[type="application/ld+json"]')
    .allTextContents();
  return scripts.flatMap((text) => flattenJsonLd(JSON.parse(text)));
}

function typesOf(nodes: readonly JsonLdNode[]): string[] {
  return nodes.flatMap((node) =>
    Array.isArray(node['@type'])
      ? [...node['@type']]
      : node['@type']
        ? [node['@type']]
        : [],
  );
}

test('public pages expose complete metadata, canonicals and structured data', async ({
  page,
}) => {
  await page.goto('/');
  await expect(page).toHaveTitle(/Donaraid/);
  await expect(page.locator('meta[name="description"]')).toHaveAttribute(
    'content',
    /3D AI characters/,
  );
  const homeCanonical = await page
    .locator('link[rel="canonical"]')
    .getAttribute('href');
  expect(homeCanonical).toMatch(/^https?:\/\/[^/]+\/?$/);
  await expect(page.locator('meta[property="og:url"]')).toHaveAttribute(
    'content',
    homeCanonical!,
  );
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute(
    'content',
    /\/og-image\.jpg$/,
  );
  await expect(page.locator('meta[name="twitter:card"]')).toHaveAttribute(
    'content',
    'summary_large_image',
  );
  const homeTypes = typesOf(await readJsonLd(page));
  expect(homeTypes).toEqual(
    expect.arrayContaining([
      'Organization',
      'WebSite',
      'SoftwareApplication',
      'FAQPage',
    ]),
  );
  const faq = (await readJsonLd(page)).find(
    (node) => node['@type'] === 'FAQPage',
  );
  expect(faq?.mainEntity?.length).toBeGreaterThan(0);

  await page.goto('/about');
  await expect(page).toHaveTitle(/About Donaraid/);
  expect(
    await page.locator('link[rel="canonical"]').getAttribute('href'),
  ).toMatch(/\/about$/);
  const aboutTypes = typesOf(await readJsonLd(page));
  expect(aboutTypes).toEqual(
    expect.arrayContaining(['AboutPage', 'BreadcrumbList']),
  );

  await page.goto('/contact');
  expect(
    await page.locator('link[rel="canonical"]').getAttribute('href'),
  ).toMatch(/\/contact$/);
  expect(typesOf(await readJsonLd(page))).toEqual(
    expect.arrayContaining(['ContactPage', 'BreadcrumbList']),
  );

  await page.goto('/sign-in');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /noindex/,
  );
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /follow/,
  );
  expect(
    await page.locator('link[rel="canonical"]').getAttribute('href'),
  ).toMatch(/\/sign-in$/);

  await page.goto('/admin/login');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /noindex/,
  );
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /nofollow/,
  );
  await page.goto('/dashboard');
  await expect(page.locator('main h1').first()).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /noindex/,
  );
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /nofollow/,
  );
});

test('robots.txt and sitemap.xml expose only public routes', async ({
  request,
}) => {
  const robotsResponse = await request.get('/robots.txt');
  expect(robotsResponse.ok()).toBe(true);
  const robots = await robotsResponse.text();
  expect(robots).toContain('User-Agent: *');
  expect(robots).toContain('Allow: /');
  expect(robots).toContain('Disallow: /dashboard');
  expect(robots).toContain('Disallow: /overlay');
  expect(robots).toContain('Disallow: /admin');
  expect(robots).toContain('Disallow: /api/');
  expect(robots).toMatch(/Sitemap: https?:\/\/.+\/sitemap\.xml/);

  const sitemapResponse = await request.get('/sitemap.xml');
  expect(sitemapResponse.ok()).toBe(true);
  const sitemap = await sitemapResponse.text();
  for (const path of [
    '/',
    '/about',
    '/author/illa-j',
    '/contact',
    '/privacy',
    '/terms',
    '/editorial-policy',
    '/content-guidelines',
  ]) {
    expect(sitemap).toContain(path === '/' ? '/</loc>' : `${path}</loc>`);
  }
  expect(sitemap).toContain('<lastmod>');
  for (const privatePath of ['/dashboard', '/overlay/', '/sign-in']) {
    expect(sitemap).not.toContain(privatePath);
  }
});

test('unknown route renders an accessible noindex 404', async ({ page }) => {
  const response = await page.goto('/definitely-missing-seo-route');
  expect(response?.status()).toBe(404);
  await expect(page).toHaveTitle(/Page not found — Donaraid/);
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    'content',
    /noindex/,
  );
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
});
