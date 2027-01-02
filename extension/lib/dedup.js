(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DonaraidDedup = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  function normalize(value) {
    return String(value || '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function createElementDeduplicator() {
    const signatures = new WeakMap();
    return {
      claim(element, text) {
        if (!element || (typeof element !== 'object' && typeof element !== 'function')) {
          return false;
        }
        const normalized = normalize(text);
        if (!normalized) return false;
        if (signatures.get(element) === normalized) return false;
        signatures.set(element, normalized);
        return true;
      },
      seed(element, text) {
        if (!element || (typeof element !== 'object' && typeof element !== 'function')) {
          return;
        }
        const normalized = normalize(text);
        if (normalized) signatures.set(element, normalized);
      },
      has(element, text) {
        return signatures.get(element) === normalize(text);
      },
    };
  }

  return { normalize, createElementDeduplicator };
});
