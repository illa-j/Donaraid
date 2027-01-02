const test = require('node:test');
const assert = require('node:assert/strict');

const outbox = require('../lib/outbox.js');

test('enqueue appends and drops the oldest events beyond max size', () => {
  let queue = [];
  let dropped = 0;
  for (let index = 0; index < 5; index += 1) {
    const result = outbox.enqueue(queue, { id: index }, 3);
    queue = result.queue;
    dropped += result.dropped;
  }
  assert.deepEqual(
    queue.map((event) => event.id),
    [2, 3, 4],
  );
  assert.equal(dropped, 2);
});

test('flush sends all events and reports Sent status', async () => {
  const result = await outbox.flush([{ id: 1 }, { id: 2 }], async () => ({
    body: { duplicate: false },
  }));
  assert.equal(result.sent, 2);
  assert.deepEqual(result.remaining, []);
  assert.equal(result.lastError, null);
  assert.equal(result.lastStatus, 'Sent');
});

test('flush reports Duplicate when backend dedupes the event', async () => {
  const result = await outbox.flush([{ id: 1 }], async () => ({
    body: { duplicate: true },
  }));
  assert.equal(result.lastStatus, 'Duplicate');
});

test('retryable failure preserves the failed event and the whole suffix', async () => {
  const events = [{ id: 1 }, { id: 2 }, { id: 3 }];
  let calls = 0;
  const result = await outbox.flush(events, async () => {
    calls += 1;
    if (calls === 2) return { retry: true, error: 'HTTP 503' };
    return { body: {} };
  });
  assert.equal(result.sent, 1);
  assert.deepEqual(
    result.remaining.map((event) => event.id),
    [2, 3],
  );
  assert.equal(result.lastStatus, 'Retrying');
  assert.equal(result.lastError, 'HTTP 503');
});

test('thrown network error preserves the suffix and stops flushing', async () => {
  const result = await outbox.flush([{ id: 1 }, { id: 2 }], async () => {
    throw new Error('offline');
  });
  assert.equal(result.sent, 0);
  assert.deepEqual(
    result.remaining.map((event) => event.id),
    [1, 2],
  );
  assert.equal(result.lastError, 'offline');
});

test('non-retryable backend rejection drops only that event', async () => {
  let calls = 0;
  const result = await outbox.flush([{ id: 1 }, { id: 2 }], async () => {
    calls += 1;
    if (calls === 1) return { error: 'Connection rejected' };
    return { body: {} };
  });
  assert.equal(result.sent, 1);
  assert.deepEqual(result.remaining, []);
  assert.equal(result.lastStatus, 'Sent');
});

test('flush of an empty queue is a no-op', async () => {
  const result = await outbox.flush([], async () => {
    throw new Error('must not be called');
  });
  assert.deepEqual(result, {
    remaining: [],
    sent: 0,
    lastError: null,
    lastStatus: 'Idle',
  });
});
