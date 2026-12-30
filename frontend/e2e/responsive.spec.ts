import { expect, test } from '@playwright/test';

interface BoxIssue {
  readonly tag: string;
  readonly text: string;
  readonly left: number;
  readonly right: number;
  readonly viewport: number;
}

async function overflowIssues(page: import('@playwright/test').Page) {
  return page.evaluate(() => {
    const viewport = window.innerWidth;
    const docOverflow = document.documentElement.scrollWidth - viewport;
    const selector =
      'main button, main a, main input, main select, main textarea, header button, header a, footer a';
    const boxIssues: BoxIssue[] = [];
    for (const node of Array.from(document.querySelectorAll(selector))) {
      if (!(node instanceof HTMLElement)) continue;
      const rect = node.getBoundingClientRect();
      const style = window.getComputedStyle(node);
      if (
        rect.width <= 0 ||
        rect.height <= 0 ||
        style.visibility === 'hidden' ||
        style.display === 'none' ||
        style.pointerEvents === 'none'
      ) {
        continue;
      }
      if (rect.left < -1 || rect.right > viewport + 1) {
        boxIssues.push({
          tag: node.tagName,
          text: (node.textContent ?? node.getAttribute('aria-label') ?? '')
            .replace(/\s+/g, ' ')
            .trim()
            .slice(0, 60),
          left: Math.round(rect.left),
          right: Math.round(rect.right),
          viewport,
        });
      }
    }
    return { docOverflow, boxIssues };
  });
}

async function waitForPage(page: import('@playwright/test').Page) {
  await page.waitForLoadState('domcontentloaded');
  await expect(page.locator('main').first()).toBeVisible();
  await expect(page.locator('main h1').first()).toBeVisible();
}

test('public and auth pages fit mobile and tablet without horizontal overflow', async ({
  page,
}) => {
  const routes = [
    '/',
    '/about',
    '/author/illa-j',
    '/contact',
    '/privacy',
    '/sign-in',
    '/sign-up',
  ];
  for (const viewport of [
    { width: 320, height: 568 },
    { width: 768, height: 1024 },
  ]) {
    await page.setViewportSize(viewport);
    for (const route of routes) {
      await page.goto(route);
      await waitForPage(page);
      const issues = await overflowIssues(page);
      expect(
        issues.docOverflow,
        `${route} overflows at ${viewport.width}px`,
      ).toBeLessThanOrEqual(1);
      expect(
        issues.boxIssues,
        `${route} has clipped controls at ${viewport.width}px`,
      ).toEqual([]);
    }
  }
});

test('dashboard pages fit 320px and the mobile drawer traps focus and closes with Escape', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 700 });
  const routes = [
    '/dashboard',
    '/dashboard/characters',
    '/dashboard/characters/new',
    '/dashboard/collections',
    '/dashboard/animations',
    '/dashboard/channels',
    '/dashboard/triggers',
    '/dashboard/live',
    '/dashboard/live-events',
    '/dashboard/overlays',
    '/dashboard/generations',
    '/dashboard/wallet',
    '/dashboard/settings',
  ];
  for (const route of routes) {
    await page.goto(route);
    await waitForPage(page);
    const issues = await overflowIssues(page);
    expect(
      issues.docOverflow,
      `${route} overflows at 320px`,
    ).toBeLessThanOrEqual(1);
    expect(issues.boxIssues, `${route} has clipped controls at 320px`).toEqual(
      [],
    );
  }

  await page.goto('/dashboard');
  await waitForPage(page);
  const openButton = page.getByRole('button', {
    name: 'Open navigation menu',
  });
  await openButton.click();
  const dialog = page.getByRole('dialog', { name: 'Dashboard navigation' });
  await expect(dialog).toBeVisible();
  await expect(dialog).toHaveAttribute('aria-modal', 'true');
  for (let index = 0; index < 6; index += 1) {
    await page.keyboard.press('Tab');
    expect(
      await page.evaluate(() =>
        document
          .getElementById('dashboard-mobile-nav')
          ?.contains(document.activeElement),
      ),
    ).toBe(true);
  }
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expect(openButton).toBeFocused();
});

test('public overlay renders without overflow across OBS aspect ratios', async ({
  page,
}) => {
  const overlay = {
    id: 'ovl-responsive',
    character_id: 'char-1',
    channel_id: 'chan-1',
    is_active: true,
    character: {
      id: 'char-1',
      user_id: 'user-1',
      name: 'Bolt',
      description: 'Friendly studio robot',
      model_url: '/characters/bolt.glb',
      preview_url: '/characters/bolt-cutout.webp',
      rig_fbx_url: null,
      rigged_model_url: null,
      is_rigged: false,
      is_public: true,
      created_at: '2026-12-29T10:00:00.000Z',
      updated_at: '2026-12-29T10:00:00.000Z',
    },
    animations: [
      {
        id: 'anim-1',
        character_id: 'char-1',
        name: 'Wave hello',
        description: 'A friendly wave',
        file_url: '/characters/bolt.glb',
        duration_ms: 3000,
        clip_name: 'wave',
        is_loop: false,
        created_at: '2026-12-29T10:00:00.000Z',
        updated_at: '2026-12-29T10:00:00.000Z',
      },
    ],
  };
  await page.route('**/api/v1/public/overlays/test-token', (route) =>
    route.fulfill({ json: overlay }),
  );
  for (const viewport of [
    { width: 1920, height: 1080 },
    { width: 1080, height: 1920 },
    { width: 1080, height: 1080 },
  ]) {
    await page.setViewportSize(viewport);
    await page.goto('/overlay/test-token');
    await expect(
      page.getByRole('img', { name: /Bolt, 3D character/ }),
    ).toBeVisible();
    const issues = await overflowIssues(page);
    expect(
      issues.docOverflow,
      `overlay overflows at ${viewport.width}x${viewport.height}`,
    ).toBeLessThanOrEqual(1);
  }
});
