const test = require('node:test');
const assert = require('node:assert/strict');

const parser = require('../lib/tiktok-parser.js');
const catalog = require('../lib/catalog.js');

const FIXED_NOW = new Date('2027-01-02T12:00:00.000Z');
const OPTIONS = { catalog, now: FIXED_NOW };

test('catalog contains canonical TikTok gifts and follow', () => {
  const keys = catalog.map((item) => `${item.event_type}:${item.event_key}`);
  assert.ok(keys.includes('gift:rose'));
  assert.ok(keys.includes('gift:tiktok'));
  assert.ok(keys.includes('gift:galaxy'));
  assert.ok(keys.includes('follow:follow'));
});

test('parses gift with quantity, username and coin value', () => {
  const event = parser.parseMessageText('@mira_tv sent Rose x3', OPTIONS);
  assert.deepEqual(event, {
    event_id: null,
    type: 'gift',
    event_key: 'rose',
    event_name: 'Rose',
    occurred_at: '2027-01-02T12:00:00.000Z',
    quantity: 3,
    coin_value: 1,
    actor_username: 'mira_tv',
    actor_external_id: null,
    actor_display_name: null,
  });
});

test('matches localized gift aliases and defaults quantity to one', () => {
  const event = parser.parseMessageText('Иван подарил Розочка', OPTIONS);
  assert.ok(event);
  assert.equal(event.type, 'gift');
  assert.equal(event.event_key, 'rose');
  assert.equal(event.quantity, 1);

  const tiktokGift = parser.parseMessageText('sent TikTok', OPTIONS);
  assert.ok(tiktokGift);
  assert.equal(tiktokGift.event_key, 'tiktok');
  assert.equal(tiktokGift.coin_value, 5);
});

test('parses follows in English and Russian', () => {
  const english = parser.parseMessageText('new_fan followed you', OPTIONS);
  assert.ok(english);
  assert.equal(english.type, 'follow');
  assert.equal(english.event_key, 'follow');
  assert.equal(english.quantity, undefined);

  const russian = parser.parseMessageText('Аня подписалась на канал', OPTIONS);
  assert.ok(russian);
  assert.equal(russian.event_key, 'follow');
});

test('ignores unrelated chat messages and empty strings', () => {
  assert.equal(parser.parseMessageText('hello everyone!', OPTIONS), null);
  assert.equal(parser.parseMessageText('   ', OPTIONS), null);
});

test('parses DOM-like element with username and message id', () => {
  const element = {
    textContent: 'sent Galaxy x2',
    dataset: { messageId: 'msg-123' },
    getAttribute(name) {
      return name === 'data-message-id' ? 'msg-123' : null;
    },
    querySelector(selector) {
      if (selector.includes('username')) {
        return { textContent: '@star_fan' };
      }
      return null;
    },
  };
  const event = parser.parseMessageElement(element, catalog, {
    now: FIXED_NOW,
  });
  assert.ok(event);
  assert.equal(event.event_id, 'msg-123');
  assert.equal(event.event_key, 'galaxy');
  assert.equal(event.quantity, 2);
  assert.equal(event.coin_value, 1000);
  assert.equal(event.actor_username, 'star_fan');
  assert.equal(parser.extractMessageId(element), 'msg-123');
  assert.equal(parser.extractUsername(element, 'fallback'), 'star_fan');
});
