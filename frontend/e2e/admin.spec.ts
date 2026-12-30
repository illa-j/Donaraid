import { expect, test } from '@playwright/test';

const ADMIN_USERNAME = process.env.E2E_ADMIN_USERNAME ?? 'admin';
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'Admin12345';

async function loginAdmin(
  page: import('@playwright/test').Page,
  username: string,
  password: string,
) {
  await page.goto('/admin/login');
  await page.locator('#admin-login-username').fill(username);
  await page.locator('#admin-login-password').fill(password);
  await page.getByRole('button', { name: 'Sign in to admin' }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(
    page.getByRole('heading', { level: 1, name: 'Platform overview' }),
  ).toBeVisible();
}

async function logoutAdmin(page: import('@playwright/test').Page) {
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page).toHaveURL(/\/admin\/login$/);
}

test('admin signs in, views users, edits a profile and manages moderator access', async ({
  page,
}) => {
  const suffix = Date.now().toString(36);
  const moderator = `e2e-mod-${suffix}`;

  await loginAdmin(page, ADMIN_USERNAME, ADMIN_PASSWORD);
  await expect(page.getByText('admin', { exact: true }).first()).toBeVisible();
  await expect(
    page.getByRole('link', { name: 'Users', exact: true }),
  ).toBeVisible();

  await page.getByRole('link', { name: 'Users', exact: true }).click();
  await expect(
    page.getByRole('heading', { level: 1, name: 'Users' }),
  ).toBeVisible();
  await page.getByLabel('Search users').fill('Dev Creator');
  const userLink = page.getByRole('link', { name: 'View user' }).first();
  await expect(userLink).toBeVisible();
  await userLink.click();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Dev');
  await page.getByRole('button', { name: 'Save user' }).click();
  await expect(page.getByRole('status')).toContainText('User profile saved.');
  await page.getByRole('button', { name: 'Block user' }).click();
  await expect(page.getByRole('status')).toContainText('User blocked.');
  await page.getByRole('button', { name: 'Unblock user' }).click();
  await expect(page.getByRole('status')).toContainText('User unblocked.');

  await page.getByRole('link', { name: 'Admins', exact: true }).click();
  await page.locator('#admin-form-username').fill(moderator);
  await page.locator('#admin-form-password').fill('StrongPass2');
  await page.getByRole('button', { name: 'Create admin' }).click();
  await expect(page.getByRole('status')).toContainText(
    `Admin “${moderator}” created.`,
  );
  await expect(
    page.getByRole('listitem').filter({ hasText: moderator }),
  ).toBeVisible();

  await logoutAdmin(page);
  await loginAdmin(page, moderator, 'StrongPass2');
  await expect(
    page.getByRole('link', { name: 'Admins', exact: true }),
  ).toHaveCount(0);
  await page.goto('/admin/admins');
  await expect(
    page.getByText('Owner access is required to manage admins.'),
  ).toBeVisible();
  await logoutAdmin(page);

  await loginAdmin(page, ADMIN_USERNAME, ADMIN_PASSWORD);
  await page.getByRole('link', { name: 'Admins', exact: true }).click();
  const moderatorCard = page
    .getByRole('listitem')
    .filter({ hasText: moderator });
  await moderatorCard.getByRole('button', { name: 'Delete' }).click();
  await page.getByRole('button', { name: 'Delete admin' }).click();
  await expect(moderatorCard).toHaveCount(0);
  await logoutAdmin(page);
});

test('admin panels fit mobile and expose no horizontal overflow', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto('/admin/login');
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    ),
  ).toBeLessThanOrEqual(1);

  await loginAdmin(page, ADMIN_USERNAME, ADMIN_PASSWORD);
  for (const path of [
    '/admin',
    '/admin/users',
    '/admin/wallet',
    '/admin/settings',
    '/admin/content/characters',
  ]) {
    await page.goto(path);
    await expect(page.locator('main h1').first()).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      ),
      `${path} overflows at 320px`,
    ).toBeLessThanOrEqual(1);
  }

  await page
    .getByRole('button', { name: 'Open admin navigation menu' })
    .click();
  await expect(
    page.getByRole('dialog', { name: 'Admin navigation' }),
  ).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(
    page.getByRole('dialog', { name: 'Admin navigation' }),
  ).toHaveCount(0);
  await logoutAdmin(page);
});
