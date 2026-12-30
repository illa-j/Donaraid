import { expect, test } from '@playwright/test';

test('editor preview resolves triggers and updates the overlay iframe', async ({
  page,
}) => {
  await page.goto('/dashboard/overlays');
  await page.getByRole('button', { name: 'Customize' }).first().click();
  const frame = page.frameLocator('iframe[title="Live overlay preview"]');
  await frame
    .locator('.obs-character-3d[data-state="ready"]')
    .waitFor({ timeout: 25_000 });
  const section = page.locator(
    'section[aria-labelledby="overlay-preview-events-heading"]',
  );
  await section.getByRole('button', { name: 'Rose', exact: true }).click();
  await expect(section.getByRole('status')).toContainText(
    'Preview sent: Rose → Rose · Wave clip · Confetti burst reaction',
  );
  await expect(frame.getByText('Aww, a rose for me?')).toBeVisible();
  await expect(frame.locator('.obs-character-3d')).toHaveAttribute(
    'data-clip',
    'wave',
  );
});

test('live session, test event and public overlay WebSocket work together', async ({
  page,
  context,
}) => {
  const title = `E2E live ${Date.now().toString(36)}`;
  await page.goto('/dashboard/live');
  const goLive = page.locator('form').filter({ hasText: 'Go live' });
  const tiktokChannel = await goLive
    .locator('#go-live-channel option')
    .filter({ hasText: 'TikTok Live' })
    .first()
    .getAttribute('value');
  await goLive.locator('#go-live-channel').selectOption(tiktokChannel!);
  await goLive.locator('#go-live-title').fill(title);
  await goLive.getByRole('button', { name: 'Start live session' }).click();
  await expect(page.getByRole('status').first()).toContainText(
    'You are live on TikTok Live',
  );

  const overlayUrl = (
    await page
      .locator('section')
      .filter({ hasText: 'On air' })
      .locator('code')
      .first()
      .innerText()
  ).trim();
  const overlay = await context.newPage();
  const overlayErrors: string[] = [];
  overlay.on('pageerror', (error) => overlayErrors.push(error.message));
  overlay.on('console', (message) => {
    if (message.type() === 'error') overlayErrors.push(message.text());
  });
  await overlay.goto(overlayUrl);
  await expect(
    overlay.getByText('Live on TikTok Live · waiting for events'),
  ).toBeVisible();

  const panel = page.locator('form').filter({ hasText: 'Send a test event' });
  await panel
    .getByRole('group', { name: 'Quick preset events' })
    .getByRole('button', { name: 'Rose', exact: true })
    .click();
  await panel.getByRole('button', { name: 'Send test event' }).click();
  await expect(panel.getByRole('status')).toContainText(
    'Trigger “Rose” matched',
  );
  await expect(
    overlay.getByText('Aww, a rose for me? You are making my LEDs blush.'),
  ).toBeVisible();
  await expect(overlay.getByText('Plays animation: Wave hello')).toBeVisible();
  await expect(page.getByText('Played', { exact: true }).first()).toBeVisible({
    timeout: 10_000,
  });
  expect(overlayErrors).toEqual([]);

  await page.getByRole('button', { name: 'End live session' }).click();
  await page.getByRole('button', { name: 'End session now' }).click();
  await expect(page.getByRole('status').first()).toContainText(
    'Live session ended',
  );
  await expect(page.locator('table').getByText(title)).toBeVisible();
  await overlay.close();

  await page.goto('/dashboard/live-events');
  await expect(page.getByText('Rose').first()).toBeVisible();
});

test('mobile dashboard has no horizontal overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of [
    '/dashboard',
    '/dashboard/overlays',
    '/dashboard/triggers',
    '/dashboard/live',
    '/dashboard/wallet',
  ]) {
    await page.goto(path);
    await expect(page.locator('main h1').first()).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth,
    );
    expect(overflow, `${path} overflows horizontally`).toBe(false);
  }
});
