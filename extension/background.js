if (typeof importScripts === 'function') {
  importScripts('lib/outbox.js');
}
const outbox = globalThis.DonaraidOutbox;

const DEFAULT_API_BASE = 'http://localhost:8000/api/v1';
const MAX_QUEUE_SIZE = (outbox && outbox.DEFAULT_MAX_SIZE) || 100;
const ALARM_NAME = 'donaraid-flush';

function normalizeApiBase(value) {
  return String(value || DEFAULT_API_BASE)
    .trim()
    .replace(/\/+$/, '');
}

async function getState() {
  return chrome.storage.local.get({
    apiBase: DEFAULT_API_BASE,
    extensionToken: null,
    connection: null,
    pendingEvents: [],
    sentCount: 0,
    droppedCount: 0,
    lastEventAt: null,
    lastStatus: 'Not paired',
    lastError: null,
    pageLive: false,
  });
}

async function updateBadge() {
  const state = await getState();
  if (!state.extensionToken) {
    await chrome.action.setBadgeText({ text: '' });
    return;
  }
  if (state.lastError) {
    await chrome.action.setBadgeText({ text: '!' });
    await chrome.action.setBadgeBackgroundColor({ color: '#c9184a' });
    return;
  }
  await chrome.action.setBadgeText({ text: state.pageLive ? 'LIVE' : 'ON' });
  await chrome.action.setBadgeBackgroundColor({ color: '#047857' });
}

async function sendEvent(event, token, apiBase) {
  const response = await fetch(`${apiBase}/live/ingest`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Ingest-Token': token,
    },
    body: JSON.stringify(event),
  });
  if (response.ok) {
    let body = null;
    try {
      body = await response.json();
    } catch {
      body = null;
    }
    return { retry: false, body };
  }
  if (response.status === 401 || response.status === 403) {
    return { retry: false, error: 'Connection rejected. Pair the extension again.' };
  }
  if (response.status === 422) {
    return { retry: false, error: 'Event was rejected by Donaraid validation.' };
  }
  return { retry: true, error: `Donaraid returned HTTP ${response.status}` };
}

async function flushQueue() {
  const state = await getState();
  if (!state.extensionToken || !state.pendingEvents.length) {
    await updateBadge();
    return;
  }
  const apiBase = normalizeApiBase(state.apiBase);
  const sender = (event) => sendEvent(event, state.extensionToken, apiBase);
  const result = outbox
    ? await outbox.flush(state.pendingEvents, sender)
    : { remaining: state.pendingEvents, sent: 0, lastError: state.lastError, lastStatus: state.lastStatus };
  const patch = {
    pendingEvents: result.remaining,
    sentCount: state.sentCount + result.sent,
  };
  if (result.sent > 0) {
    patch.lastEventAt = new Date().toISOString();
  }
  if (result.lastStatus !== 'Idle') {
    patch.lastStatus = result.lastStatus;
    patch.lastError = result.lastError;
  }
  await chrome.storage.local.set(patch);
  await updateBadge();
}

async function enqueueEvent(event) {
  const state = await getState();
  if (!state.extensionToken) {
    await chrome.storage.local.set({
      lastStatus: 'Not paired',
      lastError: 'Pair the extension in the popup first.',
    });
    await updateBadge();
    return;
  }
  if (!event || typeof event !== 'object') return;
  if (!event.event_id) {
    event.event_id = `ext-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  }
  const enqueued = outbox
    ? outbox.enqueue(state.pendingEvents, event, MAX_QUEUE_SIZE)
    : { queue: [...state.pendingEvents, event].slice(-MAX_QUEUE_SIZE), dropped: 0 };
  await chrome.storage.local.set({
    pendingEvents: enqueued.queue,
    droppedCount: (state.droppedCount || 0) + enqueued.dropped,
  });
  await flushQueue();
}

function isTikTokTabSender(sender) {
  return Boolean(
    sender &&
      sender.tab &&
      typeof sender.url === 'string' &&
      sender.url.startsWith('https://www.tiktok.com/'),
  );
}

function isExtensionPageSender(sender) {
  return Boolean(
    sender &&
      !sender.tab &&
      typeof sender.url === 'string' &&
      sender.url.startsWith(`chrome-extension://${chrome.runtime.id}/`),
  );
}

function isTrustedSender(message, sender) {
  if (!message || typeof message !== 'object' || typeof message.type !== 'string') {
    return false;
  }
  if (sender && sender.id && sender.id !== chrome.runtime.id) {
    return false;
  }
  if (
    message.type === 'donaraid:live-event' ||
    message.type === 'donaraid:page-status'
  ) {
    return isTikTokTabSender(sender);
  }
  if (
    message.type === 'donaraid:disconnect' ||
    message.type === 'donaraid:config-updated'
  ) {
    return isExtensionPageSender(sender);
  }
  return false;
}

async function handleMessage(message, sender, sendResponse) {
  if (!message || typeof message !== 'object') return;
  if (!isTrustedSender(message, sender)) {
    sendResponse({ ok: false, error: 'Untrusted sender' });
    return;
  }
  if (message.type === 'donaraid:live-event') {
    await enqueueEvent(message.event);
    sendResponse({ ok: true });
    return;
  }
  if (message.type === 'donaraid:page-status') {
    await chrome.storage.local.set({ pageLive: Boolean(message.live) });
    await updateBadge();
    sendResponse({ ok: true });
    return;
  }
  if (message.type === 'donaraid:disconnect') {
    await chrome.storage.local.set({
      extensionToken: null,
      connection: null,
      pendingEvents: [],
      lastStatus: 'Not paired',
      lastError: null,
      sentCount: 0,
      droppedCount: 0,
      lastEventAt: null,
    });
    await updateBadge();
    sendResponse({ ok: true });
    return;
  }
  if (message.type === 'donaraid:config-updated') {
    await updateBadge();
    sendResponse({ ok: true });
  }
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  handleMessage(message, sender, sendResponse).catch((error) => {
    sendResponse({
      ok: false,
      error: error instanceof Error ? error.message : 'Unknown extension error',
    });
  });
  return true;
});

chrome.storage.onChanged.addListener((changes, areaName) => {
  if (areaName !== 'local') return;
  if (changes.extensionToken || changes.lastError || changes.pageLive) {
    void updateBadge();
  }
});

chrome.alarms.create(ALARM_NAME, { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_NAME) void flushQueue();
});

chrome.runtime.onInstalled.addListener(() => {
  void updateBadge();
});
chrome.runtime.onStartup.addListener(() => {
  void updateBadge();
});
void updateBadge();
