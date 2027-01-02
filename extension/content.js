(function () {
  const parser = globalThis.DonaraidTikTokParser;
  const fallbackCatalog = globalThis.DonaraidTikTokCatalog || [];
  const dedupFactory = globalThis.DonaraidDedup;
  if (!parser) return;

  let catalog = fallbackCatalog;
  const deduplicator = dedupFactory
    ? dedupFactory.createElementDeduplicator()
    : null;
  let messageCounter = 0;
  let observer = null;
  let announcedLive = false;

  function normalizeCatalog(value) {
    if (!Array.isArray(value) || value.length === 0) return fallbackCatalog;
    return value
      .filter((item) => item && typeof item === 'object')
      .map((item) => ({
        event_type: item.event_type,
        event_key: item.event_key,
        event_name: item.event_name,
        aliases: Array.isArray(item.aliases) ? item.aliases : [],
        coin_value: typeof item.coin_value === 'number' ? item.coin_value : null,
      }));
  }

  function isLivePath() {
    return /\/live(?:\/|$|\?)/.test(window.location.pathname + window.location.search);
  }

  function sendMessage(message) {
    try {
      if (!chrome.runtime || !chrome.runtime.id) return;
      chrome.runtime.sendMessage(message).catch(() => {});
    } catch {
      // Extension context can be invalidated when it is reloaded.
    }
  }

  function reportPageStatus() {
    const live = isLivePath() && Boolean(document.querySelector(parser.MESSAGE_SELECTOR));
    if (live !== announcedLive) {
      announcedLive = live;
      sendMessage({ type: 'donaraid:page-status', live });
    }
  }

  function processElement(element) {
    if (!(element instanceof Element)) return;
    const text = parser.normalizeText(element.textContent);
    if (!text) return;
    if (deduplicator) {
      if (!deduplicator.claim(element, text)) return;
    }
    const event = parser.parseMessageElement(element, catalog);
    if (!event) return;
    messageCounter += 1;
    if (!event.event_id) {
      event.event_id = `ext-${Date.now()}-${messageCounter}`;
    }
    sendMessage({ type: 'donaraid:live-event', event });
  }

  function processNode(node) {
    if (!(node instanceof Element)) return;
    if (node.matches(parser.MESSAGE_SELECTOR)) {
      processElement(node);
    }
    const nested = node.querySelectorAll(parser.MESSAGE_SELECTOR);
    for (const element of nested) {
      processElement(element);
    }
    reportPageStatus();
  }

  function startObserver() {
    if (observer) return;
    if (deduplicator) {
      for (const element of document.querySelectorAll(parser.MESSAGE_SELECTOR)) {
        deduplicator.seed(element, element.textContent);
      }
    }
    observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        if (mutation.type === 'characterData') {
          const parent = mutation.target.parentElement;
          if (parent) {
            const closest = parent.closest(parser.MESSAGE_SELECTOR);
            if (closest) processElement(closest);
          }
          continue;
        }
        for (const node of mutation.addedNodes) {
          processNode(node);
        }
      }
    });
    observer.observe(document.documentElement || document.body, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    reportPageStatus();
  }

  function loadCatalog() {
    try {
      if (!chrome.storage || !chrome.storage.local) return;
      chrome.storage.local.get({ catalog: fallbackCatalog }, (data) => {
        catalog = normalizeCatalog(data.catalog);
      });
      chrome.storage.onChanged.addListener((changes, areaName) => {
        if (areaName === 'local' && changes.catalog) {
          catalog = normalizeCatalog(changes.catalog.newValue);
        }
      });
    } catch {
      catalog = fallbackCatalog;
    }
  }

  loadCatalog();
  startObserver();
  window.addEventListener('popstate', reportPageStatus);
})();
