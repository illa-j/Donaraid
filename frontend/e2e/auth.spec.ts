import { expect, test } from '@playwright/test';

test.describe('authentication guard', () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test('redirects anonymous dashboard visits to sign-in with OAuth links', async ({
    page,
  }) => {
    await page.goto('/dashboard', { waitUntil: 'domcontentloaded' });
    await expect(page).toHaveURL('/sign-in');
    await expect(
      page.getByRole('link', { name: 'Continue with Google' }),
    ).toHaveAttribute('href', '/api/v1/users/auth/google/start');
    await expect(
      page.getByRole('link', { name: 'Continue with Telegram' }),
    ).toHaveAttribute('href', '/api/v1/users/auth/telegram/start');
  });
});

test('authenticated user can sign out and loses dashboard access', async ({
  page,
}) => {
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { level: 1 })).toContainText(
    'Welcome back',
  );
  await page.getByRole('button', { name: 'Sign out' }).first().click();
  await expect(page).toHaveURL('/sign-in');
  await page.goto('/dashboard', { waitUntil: 'domcontentloaded' });
  await expect(page).toHaveURL('/sign-in');
});
