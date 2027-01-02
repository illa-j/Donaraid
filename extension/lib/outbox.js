(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DonaraidOutbox = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const DEFAULT_MAX_SIZE = 100;

  function enqueue(queue, event, maxSize) {
    const limit =
      Number.isInteger(maxSize) && maxSize > 0 ? maxSize : DEFAULT_MAX_SIZE;
    const base = Array.isArray(queue) ? queue : [];
    const next = [...base, event];
    if (next.length <= limit) {
      return { queue: next, dropped: 0 };
    }
    const dropped = next.length - limit;
    return { queue: next.slice(-limit), dropped };
  }

  async function flush(queue, send) {
    const pending = Array.isArray(queue) ? [...queue] : [];
    const remaining = [];
    let sent = 0;
    let lastError = null;
    let lastStatus = 'Idle';

    for (let index = 0; index < pending.length; index += 1) {
      const event = pending[index];
      let result;
      try {
        result = await send(event);
      } catch (error) {
        remaining.push(...pending.slice(index));
        lastError = error instanceof Error ? error.message : 'Network error';
        lastStatus = 'Retrying';
        break;
      }
      if (result && result.retry) {
        remaining.push(...pending.slice(index));
        lastError = result.error || 'Retrying';
        lastStatus = 'Retrying';
        break;
      }
      if (result && result.error) {
        lastError = result.error;
        lastStatus = 'Error';
        continue;
      }
      sent += 1;
      lastError = null;
      lastStatus =
        result && result.body && result.body.duplicate ? 'Duplicate' : 'Sent';
    }

    return { remaining, sent, lastError, lastStatus };
  }

  return { DEFAULT_MAX_SIZE, enqueue, flush };
});
