import { readFileSync } from 'node:fs';
import { expect, test, type Page } from '@playwright/test';

const ADMIN_USERNAME = process.env.E2E_ADMIN_USERNAME ?? 'admin';
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'Admin12345';

const axeSource = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const AXE_TAGS = [
  'wcag2a',
  'wcag2aa',
  'wcag21a',
  'wcag21aa',
  'wcag22aa',
  'best-practice',
];

interface AxeViolation {
  readonly id: string;
  readonly impact: string | null;
  readonly help: string;
  readonly nodes: readonly {
    readonly target: readonly unknown[];
    readonly failureSummary?: string;
  }[];
}

async function runAxe(page: Page) {
  await page.addScriptTag({ content: axeSource });
  return page.evaluate(async (tags) => {
    const axe = (
      window as unknown as {
        readonly axe: {
          readonly run: (
            context: Document,
            options: unknown,
          ) => Promise<{ readonly violations: AxeViolation[] }>;
        };
      }
    ).axe;
    const results = await axe.run(document, {
      runOnly: { type: 'tag', values: tags },
    });
    return results.violations;
  }, AXE_TAGS);
}

function summarize(violations: readonly AxeViolation[]) {
  return violations.map((violation) => ({
    id: violation.id,
    impact: violation.impact,
    help: violation.help,
    targets: violation.nodes.slice(0, 4).map((node) => node.target.join(' ')),
  }));
}

async function auditRoute(
  page: Page,
  route: string,
  viewport: { width: number; height: number },
) {
  await page.setViewportSize(viewport);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(route);
  await expect(page.locator('main').first()).toBeVisible();
  if (route.startsWith('/dashboard')) {
    await expect(page.locator('main h1').first()).toBeVisible();
  }
  const violations = await runAxe(page);
  expect(
    summarize(violations),
    `${route} has axe violations at ${viewport.width}px`,
  ).toEqual([]);
}

test('public and auth pages have no axe violations on desktop and mobile', async ({
  page,
}) => {
  const routes = ['/', '/about', '/contact', '/sign-in', '/sign-up'];
  for (const route of routes) {
    await auditRoute(page, route, { width: 1440, height: 900 });
    await auditRoute(page, route, { width: 390, height: 844 });
  }
  expect(routes.length * 2).toBe(10);
});

test('dashboard pages have no axe violations on desktop and mobile', async ({
  page,
}) => {
  const desktopRoutes = [
    '/dashboard',
    '/dashboard/triggers',
    '/dashboard/live',
    '/dashboard/overlays',
    '/dashboard/settings',
    '/dashboard/wallet',
    '/dashboard/characters/new',
  ];
  const mobileRoutes = [
    '/dashboard',
    '/dashboard/triggers',
    '/dashboard/live',
    '/dashboard/overlays',
  ];
  for (const route of desktopRoutes) {
    await auditRoute(page, route, { width: 1440, height: 900 });
  }
  for (const route of mobileRoutes) {
    await auditRoute(page, route, { width: 390, height: 844 });
  }
  expect(desktopRoutes.length + mobileRoutes.length).toBe(11);
});

test('admin pages have no axe violations on desktop and mobile', async ({
  page,
}) => {
  await page.goto('/admin/login');
  await page.locator('#admin-login-username').fill(ADMIN_USERNAME);
  await page.locator('#admin-login-password').fill(ADMIN_PASSWORD);
  await page.getByRole('button', { name: 'Sign in to admin' }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(
    page.getByRole('heading', { level: 1, name: 'Platform overview' }),
  ).toBeVisible();

  const desktopRoutes = [
    '/admin',
    '/admin/users',
    '/admin/admins',
    '/admin/wallet',
    '/admin/settings',
    '/admin/content/characters',
  ];
  for (const route of desktopRoutes) {
    await auditRoute(page, route, { width: 1440, height: 900 });
  }
  for (const route of ['/admin', '/admin/users', '/admin/admins']) {
    await auditRoute(page, route, { width: 390, height: 844 });
  }
  expect(desktopRoutes.length + 3).toBe(9);
});
