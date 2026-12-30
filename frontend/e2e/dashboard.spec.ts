import { expect, test } from '@playwright/test';

test('dashboard overview loads seeded API data', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { level: 1 })).toContainText(
    'Welcome back',
  );
  await expect(
    page.getByRole('heading', { name: 'Your characters' }),
  ).toBeVisible();
  await expect(page.getByText('Bolt').first()).toBeVisible();
  expect(errors).toEqual([]);
});

test('profile, channels and collections CRUD work against the API', async ({
  page,
}) => {
  const suffix = Date.now().toString(36);

  await page.goto('/dashboard/settings');
  const firstName = page.locator('#settings-first-name');
  const originalName = await firstName.inputValue();
  await firstName.fill(`${originalName} E2E`);
  await page.getByRole('button', { name: 'Save profile' }).click();
  await expect(page.getByRole('status').first()).toContainText('Profile saved');
  await firstName.fill(originalName);
  await page.getByRole('button', { name: 'Save profile' }).click();
  await expect(page.getByRole('status').first()).toContainText('Profile saved');

  await page.goto('/dashboard/channels');
  const channelForm = page
    .locator('form')
    .filter({ hasText: 'Connect a channel' });
  await channelForm.locator('#channel-platform').selectOption('youtube');
  await channelForm.locator('#channel-external-id').fill(`UC_e2e_${suffix}`);
  await channelForm.locator('#channel-display-name').fill('E2E YouTube');
  await channelForm.getByRole('button', { name: 'Connect channel' }).click();
  await expect(page.getByRole('status').first()).toContainText(
    'YouTube channel connected',
  );
  const card = page.locator('article').filter({ hasText: 'E2E YouTube' });
  await expect(card).toHaveCount(1);
  await card.getByRole('button', { name: 'Edit' }).click();
  await card
    .locator('input[id^="edit-channel-name-"]')
    .fill('E2E YouTube Edited');
  await card.getByRole('button', { name: 'Save channel' }).click();
  await expect(card.getByRole('status')).toContainText('Channel saved');
  await card.getByRole('button', { name: 'Deactivate' }).click();
  await expect(card).toContainText('Inactive');
  await card.getByRole('button', { name: 'Activate' }).click();
  await expect(card).toContainText('Active');
  await card.getByRole('button', { name: 'Delete' }).click();
  await card.getByRole('button', { name: 'Delete channel' }).click();
  await expect(card).toHaveCount(0);

  await page.goto('/dashboard/collections');
  await page.getByRole('button', { name: 'New collection' }).first().click();
  await page.locator('#collection-name').fill(`E2E Collection ${suffix}`);
  await page.getByRole('button', { name: 'Create collection' }).click();
  await expect(page.getByRole('status').first()).toContainText(
    'Collection created',
  );
  const collectionCheckbox = page
    .locator('label')
    .filter({ hasText: 'Bolt' })
    .locator('input[type=checkbox]')
    .first();
  await collectionCheckbox.click();
  await expect(collectionCheckbox).toBeChecked();
  await page.getByRole('button', { name: 'Delete collection' }).click();
  await page.getByRole('button', { name: 'Delete collection' }).last().click();
  await expect(page.getByRole('status').first()).toContainText(
    'Collection deleted',
  );
});

test('trigger CRUD works and validates the action requirement', async ({
  page,
}) => {
  const suffix = Date.now().toString(36);
  await page.goto('/dashboard/triggers');
  const form = page.locator('form').filter({ hasText: 'New trigger' });
  await form.locator('#trigger-event-key').fill(`e2e_${suffix}`);
  await form.locator('#trigger-event-name').fill('E2E Trigger');
  await form.getByRole('button', { name: 'Create trigger' }).click();
  await expect(form.getByRole('alert')).toContainText(
    'Add an animation or a line',
  );
  await form.locator('#trigger-line').fill('E2E line');
  await form.getByRole('button', { name: 'Create trigger' }).click();
  await expect(page.getByRole('status').first()).toContainText(
    'Trigger created',
  );
  const card = page.locator('article').filter({ hasText: 'E2E Trigger' });
  await expect(card).toHaveCount(1);
  await card.getByRole('button', { name: 'Disable' }).click();
  await expect(card).toContainText('Disabled');
  await card.getByRole('button', { name: 'Enable' }).click();
  await expect(card).toContainText('Enabled');
  await card.getByRole('button', { name: 'Delete' }).click();
  await card.getByRole('button', { name: 'Delete trigger' }).click();
  await expect(card).toHaveCount(0);
});
