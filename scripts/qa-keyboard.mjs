import { chromium } from 'playwright-core';

const BASE_URL = (process.env.BASE_URL ?? 'http://localhost:3000').replace(
  /\/+$/,
  '',
);
const CHROME_PATH = process.env.CHROME_PATH ?? '/usr/sbin/google-chrome';

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: [
    '--no-sandbox',
    '--enable-unsafe-swiftshader',
    '--use-angle=swiftshader',
  ],
});

const checks = [];

function assert(condition, message) {
  if (!condition) throw new Error(message);
  checks.push(message);
}

function isDevNoise(text) {
  return (
    text.includes('/_next/hmr') || text.includes('WebSocket connection to')
  );
}

async function gotoReady(page, path = '/') {
  await page.goto(`${BASE_URL}${path}`, { waitUntil: 'load' });
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(400);
}

async function activeInfo(page) {
  return page.evaluate(() => {
    const element = document.activeElement;
    if (!(element instanceof HTMLElement)) {
      return { tag: '', id: '', text: '', ariaLabel: '', className: '' };
    }
    return {
      tag: element.tagName,
      id: element.id,
      text: (element.textContent ?? '').replace(/\s+/g, ' ').trim(),
      ariaLabel: element.getAttribute('aria-label') ?? '',
      className: element.className,
    };
  });
}

async function pressTabTo(
  page,
  predicate,
  { shift = false, max = 160, label } = {},
) {
  for (let index = 0; index < max; index += 1) {
    await page.keyboard.press(shift ? 'Shift+Tab' : 'Tab');
    const info = await activeInfo(page);
    if (predicate(info)) return info;
  }
  throw new Error(`Could not reach ${label ?? 'target'} with the keyboard`);
}

function collectErrors(page) {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error' && !isDevNoise(message.text())) {
      errors.push(message.text());
    }
  });
  return errors;
}

/* ------------------------------- desktop ------------------------------- */

{
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  const errors = collectErrors(page);
  await gotoReady(page);

  // Skip link appears on first Tab and jumps to main content.
  await page.keyboard.press('Tab');
  let info = await activeInfo(page);
  assert(
    info.className.includes('skip-link'),
    'First Tab focuses the skip link',
  );
  const skipBox = await page.locator('.skip-link').boundingBox();
  assert(
    Boolean(skipBox) && skipBox.y >= 0 && skipBox.y + skipBox.height <= 900,
    'Skip link becomes visible when focused',
  );
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  info = await activeInfo(page);
  assert(info.id === 'main-content', 'Skip link moves focus to main content');

  // Hero: CTAs and the interactive 3D Bolt figure.
  info = await pressTabTo(
    page,
    (item) => item.tag === 'A' && item.text.includes('Get early access'),
    { label: 'hero primary CTA' },
  );
  assert(
    info.className.includes('btn-primary'),
    'Hero primary CTA is reachable via Tab',
  );
  info = await pressTabTo(
    page,
    (item) => item.text.includes('Try the live demo'),
    {
      label: 'hero demo CTA',
    },
  );
  assert(
    info.className.includes('btn-secondary'),
    'Hero secondary CTA is reachable via Tab',
  );
  info = await pressTabTo(
    page,
    (item) => item.ariaLabel.includes('Bolt, the 3D Donaraid robot'),
    { label: 'hero Bolt figure' },
  );
  assert(
    info.ariaLabel.includes('click to make it react'),
    'Hero 3D Bolt exposes a keyboard action',
  );
  await page.keyboard.press('Enter');

  // Live demo: SFX toggle and the gift menu.
  await pressTabTo(page, (item) => item.text.includes('SFX'), {
    label: 'SFX toggle',
  });
  assert(true, 'SFX toggle is reachable via Tab');
  await pressTabTo(
    page,
    (item) => item.text.includes('Rose') && item.text.includes('Blows a kiss'),
    { label: 'Rose gift button' },
  );
  await page.keyboard.press('Enter');
  await page.waitForTimeout(250);
  const bubble = await page.locator('#demo [role="status"]').innerText();
  assert(
    bubble.includes('Aww, a rose for me?'),
    'Keyboard-activated Rose gift triggers the speech bubble',
  );
  const activeGift = await page
    .locator('#demo .gift-row.is-active')
    .innerText();
  assert(activeGift.includes('Rose'), 'Rose gift row shows its active state');
  const demoPanel = (
    await page.locator('#demo .grid > .paint').nth(1).innerText()
  ).replace(/\s+/g, ' ');
  assert(
    /gifts sent\s+1/i.test(demoPanel),
    'Gift counters update from the keyboard',
  );

  // Pricing: slider keys and preset buttons.
  await pressTabTo(page, (item) => item.id === 'hours-live', {
    max: 140,
    label: 'cost slider',
  });
  await page.keyboard.press('End');
  await page.waitForTimeout(150);
  let pricingText = (await page.locator('#pricing').innerText()).replace(
    /\s+/g,
    ' ',
  );
  assert(
    pricingText.includes('$936'),
    'Slider End key updates the estimate to $936',
  );
  await page.keyboard.press('Home');
  await page.waitForTimeout(150);
  pricingText = (await page.locator('#pricing').innerText()).replace(
    /\s+/g,
    ' ',
  );
  assert(
    pricingText.includes('$23'),
    'Slider Home key updates the estimate to $23',
  );
  await pressTabTo(
    page,
    (item) => item.text.includes('Non-stop') && item.text.includes('30h'),
    { label: '30h preset' },
  );
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  pricingText = (await page.locator('#pricing').innerText()).replace(
    /\s+/g,
    ' ',
  );
  assert(
    pricingText.includes('$702'),
    'Preset button recalculates the estimate to $702',
  );

  // FAQ accordion.
  await pressTabTo(
    page,
    (item) =>
      item.tag === 'SUMMARY' && item.text.includes('camera, microphone'),
    { max: 80, label: 'second FAQ summary' },
  );
  assert(true, 'FAQ summaries are keyboard focusable');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  const faqOpen = await page
    .locator('#faq details')
    .evaluateAll((elements) => elements.map((element) => element.open));
  assert(
    faqOpen[1] === true && faqOpen[0] === false,
    'Enter toggles an FAQ item and closes the previous one',
  );
  await page.keyboard.press('Enter');

  // Early-access waitlist form.
  await pressTabTo(page, (item) => item.id === 'waitlist-email', {
    max: 120,
    label: 'waitlist email',
  });
  await page.keyboard.type('not-an-email');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  const hint = await page.locator('#waitlist-hint').innerText();
  assert(
    hint.includes("doesn't look right"),
    'Invalid email shows an error alert',
  );
  await page.keyboard.press('Control+A');
  await page.keyboard.type('keyboard@donaraid.com');
  await page.keyboard.press('Enter');
  await page.waitForTimeout(200);
  const ctaStatus = await page
    .locator('#early-access [role="status"]')
    .innerText();
  assert(
    ctaStatus.includes("YOU'RE ON THE LIST!"),
    'Valid email submits with Enter and shows confirmation',
  );
  await page.evaluate(() =>
    window.localStorage.removeItem('donaraid_waitlist'),
  );

  assert(errors.length === 0, 'Desktop keyboard flow has no console errors');
  await context.close();
}

/* ------------------------------- mobile -------------------------------- */

{
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  const errors = collectErrors(page);
  await gotoReady(page);

  await page.keyboard.press('Tab');
  const info = await pressTabTo(
    page,
    (item) => item.ariaLabel === 'Open menu',
    { max: 12, label: 'menu button' },
  );
  assert(
    info.ariaLabel === 'Open menu',
    'Mobile menu button is reachable by Tab',
  );
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  assert(
    (await page
      .locator('button[aria-controls="mobile-navigation"]')
      .getAttribute('aria-expanded')) === 'true',
    'Enter opens the mobile menu',
  );
  assert(
    (await page.locator('#mobile-navigation').getAttribute('hidden')) === null,
    'Mobile navigation panel becomes visible',
  );
  assert(
    await page.evaluate(() =>
      document.getElementById('main-content')?.hasAttribute('inert'),
    ),
    'Page content is inert while the mobile menu is open',
  );

  // Focus stays trapped inside the header while tabbing.
  let trapped = true;
  for (let index = 0; index < 12; index += 1) {
    await page.keyboard.press('Tab');
    const insideHeader = await page.evaluate(
      () =>
        document.querySelector('header')?.contains(document.activeElement) ??
        false,
    );
    if (!insideHeader) trapped = false;
  }
  assert(trapped, 'Tab focus stays inside the open mobile menu');

  // Follow a mobile menu link with the keyboard.
  await pressTabTo(
    page,
    (item) => item.text.startsWith('01') && item.text.includes('Live demo'),
    { max: 14, label: 'mobile Live demo link' },
  );
  await page.keyboard.press('Enter');
  await page.waitForTimeout(700);
  const demoTop = await page.evaluate(
    () => document.getElementById('demo')?.getBoundingClientRect().top ?? -1,
  );
  assert(
    demoTop >= 0 && demoTop < 160,
    'Activating a mobile menu link scrolls to its section',
  );
  assert(
    (await page.locator('#mobile-navigation').getAttribute('hidden')) !== null,
    'Mobile menu closes after following a link',
  );
  assert(
    (await page.evaluate(() => document.activeElement?.id)) === 'demo',
    'Focus moves to the target section after mobile navigation',
  );

  // Escape closes the menu and restores focus to the toggle.
  await page.locator('button[aria-controls="mobile-navigation"]').focus();
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(150);
  const afterEscape = await activeInfo(page);
  assert(
    afterEscape.tag === 'BUTTON' && afterEscape.ariaLabel === 'Open menu',
    'Escape closes the mobile menu and returns focus to its button',
  );
  assert(
    await page.evaluate(
      () => !document.getElementById('main-content')?.hasAttribute('inert'),
    ),
    'Page content becomes interactive again after closing the menu',
  );
  assert(errors.length === 0, 'Mobile keyboard flow has no console errors');
  await context.close();
}

await browser.close();
console.log(`qa:keyboard passed: ${checks.length}/${checks.length} checks.`);
