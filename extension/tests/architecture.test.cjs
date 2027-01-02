const test = require('node:test');
const assert = require('node:assert/strict');
const { existsSync, readFileSync } = require('node:fs');
const path = require('node:path');

const EXTENSION_ROOT = path.join(__dirname, '..');
const REPO_ROOT = path.join(EXTENSION_ROOT, '..');

function readExtensionFile(relativePath) {
  return readFileSync(path.join(EXTENSION_ROOT, relativePath), 'utf8');
}

function readRepoFile(relativePath) {
  return readFileSync(path.join(REPO_ROOT, relativePath), 'utf8');
}

const PRODUCTION_SOURCES = [
  'background.js',
  'content.js',
  'popup.js',
  'lib/catalog.js',
  'lib/tiktok-parser.js',
  'lib/outbox.js',
  'lib/dedup.js',
];

test('content script and parser never touch the network directly', () => {
  for (const relativePath of ['content.js', 'lib/tiktok-parser.js']) {
    const source = readExtensionFile(relativePath);
    assert.doesNotMatch(source, /\bfetch\s*\(/, relativePath);
    assert.doesNotMatch(source, /XMLHttpRequest/, relativePath);
    assert.doesNotMatch(source, /new\s+WebSocket/, relativePath);
  }
});

test('extension sources never inject or execute page-controlled code', () => {
  for (const relativePath of PRODUCTION_SOURCES) {
    const source = readExtensionFile(relativePath);
    assert.doesNotMatch(source, /\.innerHTML\s*=/, relativePath);
    assert.doesNotMatch(source, /\.outerHTML\s*=/, relativePath);
    assert.doesNotMatch(source, /document\.write\s*\(/, relativePath);
    assert.doesNotMatch(source, /\beval\s*\(/, relativePath);
    assert.doesNotMatch(source, /new\s+Function\s*\(/, relativePath);
  }
});

test('extension token is never rendered or logged from popup/background', () => {
  for (const relativePath of ['background.js', 'popup.js']) {
    const source = readExtensionFile(relativePath);
    assert.doesNotMatch(source, /console\.\w+\([^)]*[Tt]oken/, relativePath);
    assert.doesNotMatch(source, /textContent\s*=[^;\n]*\btoken\b/, relativePath);
    assert.doesNotMatch(source, /innerHTML\s*=[^;\n]*\btoken\b/, relativePath);
  }
  const popupSource = readExtensionFile('popup.js');
  assert.match(popupSource, /extensionToken:\s*data\.token/);
});

test('background only trusts messages from TikTok tabs or its own pages', () => {
  const source = readExtensionFile('background.js');
  assert.match(source, /sender\.id !== chrome\.runtime\.id/);
  assert.match(source, /isTikTokTabSender/);
  assert.match(source, /isExtensionPageSender/);
  assert.match(source, /Untrusted sender/);
});

test('manifest keeps permissions minimal and MV3-shaped', () => {
  const manifest = JSON.parse(readExtensionFile('manifest.json'));
  assert.equal(manifest.manifest_version, 3);
  assert.deepEqual([...manifest.permissions].sort(), ['alarms', 'storage']);
  assert.deepEqual(manifest.host_permissions, [
    'https://www.tiktok.com/*',
    'http://localhost:8000/*',
    'http://127.0.0.1:8000/*',
  ]);
  assert.deepEqual(manifest.optional_host_permissions, ['https://*/*']);
  assert.equal(manifest.background.service_worker, 'background.js');
  assert.deepEqual(manifest.content_scripts[0].matches, [
    'https://www.tiktok.com/*',
  ]);
  for (const script of manifest.content_scripts[0].js) {
    assert.ok(
      existsSync(path.join(EXTENSION_ROOT, script)),
      `content script exists: ${script}`,
    );
  }
  for (const iconPath of Object.values(manifest.icons)) {
    assert.ok(
      existsSync(path.join(EXTENSION_ROOT, iconPath)),
      `icon exists: ${iconPath}`,
    );
  }
});

test('fallback catalog stays in parity with the backend catalog', () => {
  const backendSource = readRepoFile(
    'backend/src/domain/constants/live_extension.py',
  );
  const backendKeys = [
    ...backendSource.matchAll(/event_key="([a-z_]+)"/g),
  ]
    .map((match) => match[1])
    .sort();
  const extensionCatalog = require('../lib/catalog.js');
  const extensionKeys = extensionCatalog
    .map((item) => item.event_key)
    .sort();
  assert.deepEqual(extensionKeys, backendKeys);
});
