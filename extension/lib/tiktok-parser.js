(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DonaraidTikTokParser = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const FOLLOW_PATTERN =
    /(?:^|[^\p{L}\p{N}])(followed|is following|follow|подписался|подписалась|новая подписка)(?:$|[^\p{L}\p{N}])/iu;
  const MESSAGE_SELECTOR = [
    '[data-e2e="chat-message"]',
    '[data-e2e="gift-message"]',
    '[data-e2e*="chat-message"]',
    '[class*="DivChatMessage"]',
    '[class*="ChatMessage"]',
    '.webcast-chatroom___item',
  ].join(',');

  function normalizeText(value) {
    return String(value || '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function escapeRegExp(value) {
    return String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function extractUsername(element, text) {
    if (element && typeof element.querySelector === 'function') {
      const node = element.querySelector(
        '[data-e2e="message-username"], [data-e2e*="username"], [class*="username"], [class*="UserName"]',
      );
      if (node && node.textContent) {
        const name = normalizeText(node.textContent).replace(/^@/, '');
        if (name) return name;
      }
      const link = element.querySelector('a[href*="tiktok.com/@"]');
      if (link) {
        const href = link.getAttribute ? link.getAttribute('href') : '';
        const match = String(href || '').match(/tiktok\.com\/@([A-Za-z0-9_.]+)/);
        if (match) return match[1];
      }
    }
    const handle = text.match(/@([A-Za-z0-9_.]{2,32})/);
    return handle ? handle[1] : null;
  }

  function extractMessageId(element) {
    if (!element || typeof element.getAttribute !== 'function') return null;
    const candidates = [
      element.getAttribute('data-message-id'),
      element.getAttribute('data-id'),
      element.dataset ? element.dataset.messageId : null,
    ];
    for (const candidate of candidates) {
      if (typeof candidate === 'string' && candidate.trim()) {
        return candidate.trim().slice(0, 255);
      }
    }
    return null;
  }

  function findGift(text, catalog) {
    const lower = text.toLowerCase();
    const items = Array.isArray(catalog) ? catalog : [];
    let best = null;
    for (const item of items) {
      if (!item || item.event_type !== 'gift') continue;
      const terms = [item.event_name, item.event_key, ...(item.aliases || [])]
        .filter((term) => typeof term === 'string' && term.trim())
        .map((term) => term.trim().toLowerCase());
      for (const term of terms) {
        const pattern = new RegExp(
          `(?:^|[^\\p{L}\\p{N}])${escapeRegExp(term)}(?:$|[^\\p{L}\\p{N}])`,
          'iu',
        );
        const match = pattern.exec(lower);
        if (!match) continue;
        const score = term.length;
        if (!best || score > best.score) {
          best = { item, term, score, index: match.index };
        }
      }
    }
    if (!best) return null;
    const after = lower.slice(best.index + best.term.length);
    const quantityMatch =
      after.match(/\b[x×]\s*(\d{1,4})\b/) || after.match(/^\s*(\d{1,4})\s*[x×]\b/);
    const quantity = quantityMatch ? Number(quantityMatch[1]) : 1;
    return {
      item: best.item,
      quantity: Number.isFinite(quantity) && quantity > 0 ? quantity : 1,
    };
  }

  function parseMessageText(rawText, options) {
    const text = normalizeText(rawText);
    if (!text) return null;
    const catalog = options && Array.isArray(options.catalog) ? options.catalog : [];
    const username =
      options && options.actorUsername
        ? options.actorUsername
        : extractUsername(options && options.element, text);
    const now =
      options && options.now instanceof Date
        ? options.now
        : new Date();
    const occurredAt = now.toISOString();
    const externalEventId =
      options && options.externalEventId ? String(options.externalEventId) : null;
    const actor = {
      actor_username: username || null,
      actor_external_id: null,
      actor_display_name: null,
    };

    const gift = findGift(text, catalog);
    if (gift) {
      return {
        event_id: externalEventId,
        type: 'gift',
        event_key: gift.item.event_key,
        event_name: gift.item.event_name,
        occurred_at: occurredAt,
        quantity: gift.quantity,
        coin_value: gift.item.coin_value ?? null,
        ...actor,
      };
    }

    if (FOLLOW_PATTERN.test(text)) {
      const follow =
        catalog.find((item) => item && item.event_type === 'follow') || {
          event_key: 'follow',
          event_name: 'New follower',
        };
      return {
        event_id: externalEventId,
        type: 'follow',
        event_key: follow.event_key,
        event_name: follow.event_name,
        occurred_at: occurredAt,
        ...actor,
      };
    }
    return null;
  }

  function parseMessageElement(element, catalog, options) {
    if (!element) return null;
    const text = normalizeText(element.textContent);
    if (!text) return null;
    return parseMessageText(text, {
      ...options,
      catalog,
      element,
      externalEventId: extractMessageId(element),
    });
  }

  return {
    MESSAGE_SELECTOR,
    normalizeText,
    extractUsername,
    extractMessageId,
    parseMessageText,
    parseMessageElement,
  };
});
