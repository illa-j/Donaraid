import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { chromium } from 'playwright-core';

const BASE_URL = (process.env.BASE_URL ?? 'http://localhost:3000').replace(
  /\/+$/,
  '',
);
const CHROME_PATH = process.env.CHROME_PATH ?? '/usr/sbin/google-chrome';
const require = createRequire(import.meta.url);
const axeSource = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');

const VIEWPORTS = [
  { name: 'mobile-320', width: 320, height: 700 },
  { name: 'mobile-390', width: 390, height: 844 },
  { name: 'tablet-768', width: 768, height: 1024 },
  { name: 'desktop-1440', width: 1440, height: 900 },
];

const AXE_TAGS = [
  'wcag2a',
  'wcag2aa',
  'wcag21a',
  'wcag21aa',
  'wcag22aa',
  'best-practice',
];

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: [
    '--no-sandbox',
    '--enable-unsafe-swiftshader',
    '--use-angle=swiftshader',
  ],
});

let issueCount = 0;

for (const viewport of VIEWPORTS) {
  const context = await browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',
  });
  const page = await context.newPage();
  const runtimeErrors = [];
  page.on('pageerror', (error) => runtimeErrors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error') runtimeErrors.push(message.text());
  });

  await page.goto(`${BASE_URL}/`, { waitUntil: 'load' });
  await page.waitForSelector('main');
  await page.evaluate(() => document.fonts.ready);

  // Walk the full page once so lazy blocks mount before the audit.
  await page.evaluate(async () => {
    const step = Math.round(window.innerHeight * 0.8);
    for (let y = 0; y <= document.documentElement.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await new Promise((resolve) => setTimeout(resolve, 60));
    }
    window.scrollTo(0, 0);
  });
  await page.evaluate(
    () =>
      new Promise((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve(null))),
      ),
  );

  await page.addScriptTag({ content: axeSource });
  const results = await page.evaluate(
    async (tags) =>
      window.axe.run(document, {
        runOnly: { type: 'tag', values: tags },
      }),
    AXE_TAGS,
  );

  const violations = results.violations;
  const nodeCount = violations.reduce(
    (sum, item) => sum + item.nodes.length,
    0,
  );
  issueCount += nodeCount + runtimeErrors.length;

  console.log(
    `${viewport.name} (${viewport.width}x${viewport.height}): ${violations.length} rule(s), ${nodeCount} node(s)`,
  );
  for (const violation of violations) {
    const targets = violation.nodes
      .slice(0, 4)
      .map((node) => node.target.join(' '))
      .join(' | ');
    console.log(
      `  - ${violation.id} [${violation.impact}] ×${violation.nodes.length}: ${targets}`,
    );
    const summary = violation.nodes[0]?.failureSummary;
    if (summary) console.log(`    ${summary.replace(/\n/g, ' ')}`);
  }
  for (const error of runtimeErrors.slice(0, 4)) {
    console.log(`  console error: ${error.slice(0, 240)}`);
  }

  await context.close();
}

await browser.close();

if (issueCount > 0) {
  console.error(`\nqa:axe failed with ${issueCount} issue(s).`);
  process.exit(1);
}
console.log(
  `\nqa:axe passed: 0 violations across ${VIEWPORTS.length} viewports.`,
);
