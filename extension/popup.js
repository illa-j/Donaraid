const DEFAULT_API_BASE = 'http://localhost:8000/api/v1';

const elements = {
  badge: document.getElementById('badge'),
  pairingSection: document.getElementById('pairing-section'),
  connectedSection: document.getElementById('connected-section'),
  apiBase: document.getElementById('api-base'),
  pairingCode: document.getElementById('pairing-code'),
  pairButton: document.getElementById('pair-button'),
  pairError: document.getElementById('pair-error'),
  connectionOverlay: document.getElementById('connection-overlay'),
  connectionName: document.getElementById('connection-name'),
  pageStatus: document.getElementById('page-status'),
  lastEvent: document.getElementById('last-event'),
  sentCount: document.getElementById('sent-count'),
  droppedCount: document.getElementById('dropped-count'),
  connectionError: document.getElementById('connection-error'),
  openLiveButton: document.getElementById('open-live-button'),
  disconnectButton: document.getElementById('disconnect-button'),
};

function normalizeApiBase(value) {
  return String(value || DEFAULT_API_BASE)
    .trim()
    .replace(/\/+$/, '');
}

function showError(node, message) {
  node.textContent = message || '';
  node.hidden = !message;
}

function formatDateTime(value) {
  if (!value) return 'No events yet';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'No events yet';
  return date.toLocaleString();
}

async function ensureHostPermission(apiBase) {
  try {
    const url = new URL(apiBase);
    const originPattern = `${url.origin}/*`;
    if (!chrome.permissions || !chrome.permissions.request) return true;
    const already = await chrome.permissions.contains({
      origins: [originPattern],
    });
    if (already) return true;
    return await chrome.permissions.request({ origins: [originPattern] });
  } catch {
    return false;
  }
}

function deviceName() {
  const platform = navigator.platform || 'Browser';
  const isEdge = /Edg\//.test(navigator.userAgent);
  const brand = isEdge ? 'Edge' : 'Chrome';
  return `${brand} on ${platform}`.slice(0, 255);
}

function render(state) {
  const connected = Boolean(state.extensionToken && state.connection);
  elements.pairingSection.hidden = connected;
  elements.connectedSection.hidden = !connected;
  elements.apiBase.value = state.apiBase || DEFAULT_API_BASE;

  if (!connected) {
    elements.badge.textContent = 'Not paired';
    elements.badge.className = 'badge';
    return;
  }
  const hasError = Boolean(state.lastError);
  elements.badge.textContent = hasError ? 'Error' : 'Connected';
  elements.badge.className = hasError ? 'badge error' : 'badge ok';
  elements.connectionOverlay.textContent =
    state.connection.overlay_id || '—';
  elements.connectionName.textContent =
    state.connection.name || 'Browser extension';
  elements.pageStatus.textContent = state.pageLive
    ? 'Live chat detected'
    : 'Waiting for a live tab';
  elements.lastEvent.textContent = formatDateTime(state.lastEventAt);
  elements.sentCount.textContent = String(state.sentCount || 0);
  if (elements.droppedCount) {
    elements.droppedCount.textContent = String(state.droppedCount || 0);
  }
  showError(elements.connectionError, state.lastError || '');
}

async function refresh() {
  const state = await chrome.storage.local.get({
    apiBase: DEFAULT_API_BASE,
    extensionToken: null,
    connection: null,
    lastEventAt: null,
    lastError: null,
    sentCount: 0,
    droppedCount: 0,
    pageLive: false,
  });
  render(state);
}

async function connect() {
  showError(elements.pairError, '');
  const apiBase = normalizeApiBase(elements.apiBase.value);
  const code = elements.pairingCode.value.trim();
  if (!code) {
    showError(elements.pairError, 'Enter a pairing code first.');
    return;
  }
  const allowed = await ensureHostPermission(apiBase);
  if (!allowed) {
    showError(
      elements.pairError,
      'Allow access to the Donaraid API host to connect.',
    );
    return;
  }
  elements.pairButton.disabled = true;
  try {
    const response = await fetch(`${apiBase}/live/extension/pair`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, device_name: deviceName() }),
    });
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (!response.ok) {
      const detail =
        data && typeof data.detail === 'string'
          ? data.detail
          : `Pairing failed with HTTP ${response.status}`;
      showError(elements.pairError, detail);
      return;
    }
    await chrome.storage.local.set({
      apiBase,
      extensionToken: data.token,
      connection: data.connection,
      catalog: Array.isArray(data.catalog) ? data.catalog : [],
      lastError: null,
      lastEventAt: null,
      sentCount: 0,
    });
    elements.pairingCode.value = '';
    await refresh();
    chrome.runtime.sendMessage({ type: 'donaraid:config-updated' }).catch(() => {});
  } catch (error) {
    showError(
      elements.pairError,
      error instanceof Error ? error.message : 'Network request failed.',
    );
  } finally {
    elements.pairButton.disabled = false;
  }
}

async function disconnect() {
  await chrome.runtime.sendMessage({ type: 'donaraid:disconnect' }).catch(() => {});
  await chrome.storage.local.remove(['catalog']);
  await refresh();
}

elements.pairButton.addEventListener('click', () => void connect());
elements.disconnectButton.addEventListener('click', () => void disconnect());
elements.openLiveButton.addEventListener('click', () => {
  chrome.tabs.create({ url: 'https://www.tiktok.com/live' });
});
chrome.storage.onChanged.addListener((changes, areaName) => {
  if (areaName === 'local') void refresh();
});
void refresh();
