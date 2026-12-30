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

test('connected overlay, test event and public overlay WebSocket work together', async ({
  page,
  context,
}) => {
  await page.goto('/dashboard/live');
  await expect(
    page.getByRole('heading', { level: 1, name: 'Live studio' }),
  ).toBeVisible();

  const overlayPanel = page
    .locator('section')
    .filter({ hasText: 'Overlay in OBS' });
  const overlayUrl = (
    await overlayPanel
      .locator('code')
      .filter({ hasText: '/overlay/' })
      .first()
      .innerText()
  ).trim();
  expect(overlayUrl).toContain('/overlay/');

  const overlay = await context.newPage();
  const overlayErrors: string[] = [];
  overlay.on('pageerror', (error) => overlayErrors.push(error.message));
  overlay.on('console', (message) => {
    if (message.type() === 'error') overlayErrors.push(message.text());
  });
  const websocketPromise = overlay.waitForEvent('websocket');
  await overlay.goto(overlayUrl);
  const websocket = await websocketPromise;
  await websocket.waitForEvent('framereceived');
  await expect(
    overlay.getByText('Overlay ready · waiting for events'),
  ).toBeVisible();

  const panel = page.locator('form').filter({ hasText: 'Send a test event' });
  await panel
    .getByRole('group', { name: 'Quick preset events' })
    .getByRole('button', { name: 'Rose', exact: true })
    .click();
  await panel.getByRole('button', { name: 'Send test event' }).click();
  await expect(panel.getByRole('status')).toContainText('Event accepted');
  await expect(panel.getByRole('status')).toContainText('“Rose”');
  await expect(
    overlay.getByText('Aww, a rose for me? You are making my LEDs blush.'),
  ).toBeVisible();
  await expect(overlay.getByText('Plays animation: Wave hello')).toBeVisible();
  expect(overlayErrors).toEqual([]);

  await expect(
    page.getByRole('heading', { name: 'Recent live events' }),
  ).toBeVisible();
  await expect(page.getByText('Rose', { exact: true }).first()).toBeVisible();
  await overlay.close();

  await page.goto('/dashboard/live-events');
  await expect(page.getByLabel('Overlay')).toBeVisible();
  const eventCard = page.locator('li').filter({ hasText: 'Rose' }).first();
  await expect(eventCard).toBeVisible();
  await expect(eventCard).toContainText('Queued');
  await expect(eventCard).toContainText('Overlay');
});

test('overlay creation requires a channel and shows the ingest token once', async ({
  page,
}) => {
  await page.goto('/dashboard/overlays');
  const form = page.locator('form').filter({ hasText: 'Create an overlay' });
  const characterSelect = form.locator('#overlay-character');
  const channelSelect = form.locator('#overlay-channel');
  const characterValue = await characterSelect
    .locator('option')
    .nth(1)
    .getAttribute('value');
  const channelValue = await channelSelect
    .locator('option')
    .nth(1)
    .getAttribute('value');
  await characterSelect.selectOption(characterValue!);
  await channelSelect.selectOption(channelValue!);
  await form.getByRole('button', { name: 'Generate overlay' }).click();

  const tokenNotice = page.getByRole('region', { name: 'New ingest token' });
  await expect(tokenNotice).toBeVisible();
  await expect(tokenNotice).toContainText(
    'never shown again after you leave or refresh',
  );
  await expect(
    tokenNotice.getByRole('button', { name: 'Copy token' }),
  ).toBeVisible();
  const tokenText = await tokenNotice.locator('code').first().innerText();
  expect(tokenText.length).toBeGreaterThan(10);
  const noticeText = await tokenNotice.innerText();
  const overlayId = /overlay\s+([0-9a-f-]+)/i
    .exec(noticeText)?.[1]
    ?.toLowerCase();
  expect(overlayId).toBeTruthy();

  await page.reload();
  await expect(page.locator(`#overlay-channel-${overlayId}`)).toBeVisible();
  await expect(
    page.getByRole('region', { name: 'New ingest token' }),
  ).toHaveCount(0);
  await expect(page.getByText(tokenText, { exact: true })).toHaveCount(0);

  const card = page
    .locator('article')
    .filter({ has: page.locator(`#overlay-channel-${overlayId}`) });
  await card.getByRole('button', { name: 'Rotate ingest token' }).click();
  await card
    .getByRole('button', { name: 'Rotate ingest token' })
    .last()
    .click();
  const rotatedNotice = page.getByRole('region', { name: 'New ingest token' });
  await expect(rotatedNotice).toBeVisible();
  await expect(rotatedNotice.locator('code').first()).not.toHaveText(tokenText);

  await card.getByRole('button', { name: 'Delete', exact: true }).click();
  await card.getByRole('button', { name: 'Delete overlay' }).click();
  await expect(card).toHaveCount(0);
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
