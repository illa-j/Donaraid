const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');

const { JSDOM } = require('jsdom');

const parser = require('../lib/tiktok-parser.js');
const catalog = require('../lib/catalog.js');

const FIXTURE_HTML = readFileSync(
  path.join(__dirname, 'fixtures', 'tiktok-chat.html'),
  'utf8',
);
const FIXED_NOW = new Date('2027-01-02T12:00:00.000Z');

function fixtureElements() {
  const dom = new JSDOM(`<!doctype html><body>${FIXTURE_HTML}</body>`);
  return [...dom.window.document.querySelectorAll('[data-e2e="chat-message"]')];
}

function parseAll(elements) {
  return elements.map((element) =>
    parser.parseMessageElement(element, catalog, { now: FIXED_NOW }),
  );
}

test('fixture gift row parses with username node and message id', () => {
  const [gift] = parseAll(fixtureElements());
  assert.ok(gift);
  assert.equal(gift.type, 'gift');
  assert.equal(gift.event_key, 'rose');
  assert.equal(gift.quantity, 3);
  assert.equal(gift.coin_value, 1);
  assert.equal(gift.actor_username, 'mira_tv');
  assert.equal(gift.event_id, 'msg-gift-1');
});

test('localized gift resolves username from the profile link', () => {
  const events = parseAll(fixtureElements());
  const localized = events[1];
  assert.ok(localized);
  assert.equal(localized.event_key, 'rose');
  assert.equal(localized.quantity, 1);
  assert.equal(localized.actor_username, 'ivan.live');
});

test('combo gift parses the accumulated quantity', () => {
  const events = parseAll(fixtureElements());
  const combo = events[2];
  assert.ok(combo);
  assert.equal(combo.event_key, 'galaxy');
  assert.equal(combo.quantity, 12);
  assert.equal(combo.coin_value, 1000);
  assert.equal(combo.actor_username, 'combo_fan');
});

test('english and russian follows parse as follow events', () => {
  const events = parseAll(fixtureElements());
  assert.equal(events[3]?.type, 'follow');
  assert.equal(events[3]?.event_key, 'follow');
  assert.equal(events[3]?.actor_username, 'new_fan');
  assert.equal(events[4]?.type, 'follow');
  assert.equal(events[4]?.actor_username, 'Аня');
});

test('plain chat and gift-name substrings in other words are ignored', () => {
  const events = parseAll(fixtureElements());
  assert.equal(events[5], null);
  assert.equal(events[6], null);
});
