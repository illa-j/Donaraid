const test = require('node:test');
const assert = require('node:assert/strict');

const dedup = require('../lib/dedup.js');

test('same element with unchanged text is claimed only once', () => {
  const deduplicator = dedup.createElementDeduplicator();
  const element = {};
  assert.equal(deduplicator.claim(element, 'sent Rose'), true);
  assert.equal(deduplicator.claim(element, 'sent Rose'), false);
  assert.equal(deduplicator.claim(element, '  sent   Rose  '), false);
});

test('changed text on the same element (combo increment) is claimed again', () => {
  const deduplicator = dedup.createElementDeduplicator();
  const element = {};
  assert.equal(deduplicator.claim(element, 'sent Rose x1'), true);
  assert.equal(deduplicator.claim(element, 'sent Rose x2'), true);
  assert.equal(deduplicator.claim(element, 'sent Rose x2'), false);
});

test('identical text on different elements is claimed for each element', () => {
  const deduplicator = dedup.createElementDeduplicator();
  assert.equal(deduplicator.claim({}, 'sent Rose'), true);
  assert.equal(deduplicator.claim({}, 'sent Rose'), true);
});

test('seeded elements already on the page are not claimed', () => {
  const deduplicator = dedup.createElementDeduplicator();
  const element = {};
  deduplicator.seed(element, 'old message');
  assert.equal(deduplicator.has(element, 'old message'), true);
  assert.equal(deduplicator.claim(element, 'old message'), false);
  assert.equal(deduplicator.claim(element, 'new message'), true);
});

test('empty text is never claimed', () => {
  const deduplicator = dedup.createElementDeduplicator();
  assert.equal(deduplicator.claim({}, ''), false);
  assert.equal(deduplicator.claim({}, '   '), false);
  assert.equal(deduplicator.claim(null, 'text'), false);
});
