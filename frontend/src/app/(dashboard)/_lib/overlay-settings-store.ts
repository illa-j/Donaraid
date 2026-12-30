import {
  createDefaultOverlaySettings,
  createSettingsFromTheme,
  normalizeOverlaySettings,
  type OverlayEffectsSettings,
  type OverlaySettings,
} from '@/app/overlay/_lib/scene-config';

const OVERLAY_SETTINGS_KEY = 'donaraid_overlay_settings_v1';
const LEGACY_DASHBOARD_KEY = 'donaraid_dashboard_v1';

const DEFAULT_OVERLAY_SETTINGS = createSettingsFromTheme('neon-night');
const BLANK_OVERLAY_SETTINGS = createDefaultOverlaySettings();

type SettingsMap = Record<string, OverlaySettings>;

let settingsById: SettingsMap = {};
let legacySettingsByToken: SettingsMap = {};
let hydrated = false;
const listeners = new Set<() => void>();

function readJson(key: string): unknown {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object'
    ? (value as Record<string, unknown>)
    : null;
}

function readLegacySettings(): { byId: SettingsMap; byToken: SettingsMap } {
  const legacy = asRecord(readJson(LEGACY_DASHBOARD_KEY));
  const overlays =
    legacy && Array.isArray(legacy.overlays) ? legacy.overlays : [];
  const byId: SettingsMap = {};
  const byToken: SettingsMap = {};
  for (const item of overlays) {
    const record = asRecord(item);
    if (!record) continue;
    const id = typeof record.id === 'string' ? record.id : '';
    const token = typeof record.token === 'string' ? record.token : '';
    if (!record.settings || (!id && !token)) continue;
    const normalized = normalizeOverlaySettings(record.settings);
    if (id) byId[id] = normalized;
    if (token) byToken[token] = normalized;
  }
  return { byId, byToken };
}

function readStoredSettings(): SettingsMap {
  const raw = asRecord(readJson(OVERLAY_SETTINGS_KEY));
  const result: SettingsMap = {};
  if (!raw) return result;
  for (const [id, settings] of Object.entries(raw)) {
    if (id.trim()) result[id] = normalizeOverlaySettings(settings);
  }
  return result;
}

function ensureHydrated(): void {
  if (hydrated || typeof window === 'undefined') return;
  hydrated = true;
  const legacy = readLegacySettings();
  legacySettingsByToken = legacy.byToken;
  settingsById = { ...legacy.byId, ...readStoredSettings() };
  attachStorageListener();
}

function persist(): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(
      OVERLAY_SETTINGS_KEY,
      JSON.stringify(settingsById),
    );
  } catch {
    // localStorage can be full or blocked; keep the in-memory copy.
  }
}

function notify(): void {
  for (const listener of listeners) listener();
}

let storageAttached = false;

function attachStorageListener(): void {
  if (
    storageAttached ||
    typeof window === 'undefined' ||
    typeof window.addEventListener !== 'function'
  ) {
    return;
  }
  window.addEventListener('storage', (event: StorageEvent) => {
    if (event.key !== OVERLAY_SETTINGS_KEY) return;
    settingsById = readStoredSettings();
    notify();
  });
  storageAttached = true;
}

export function subscribeOverlaySettings(listener: () => void): () => void {
  ensureHydrated();
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function samePart(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

function preserveReferences(
  previous: OverlaySettings,
  normalized: OverlaySettings,
): OverlaySettings {
  const prevEffects = previous.effects;
  const nextEffects = normalized.effects;
  const eventReactions = samePart(
    prevEffects.eventReactions,
    nextEffects.eventReactions,
  )
    ? prevEffects.eventReactions
    : nextEffects.eventReactions;
  const triggerReactions = samePart(
    prevEffects.triggerReactions,
    nextEffects.triggerReactions,
  )
    ? prevEffects.triggerReactions
    : nextEffects.triggerReactions;
  const effectsUnchanged =
    samePart(prevEffects.ambient, nextEffects.ambient) &&
    prevEffects.intensity === nextEffects.intensity &&
    prevEffects.accent === nextEffects.accent &&
    eventReactions === prevEffects.eventReactions &&
    triggerReactions === prevEffects.triggerReactions;
  const effects: OverlayEffectsSettings = effectsUnchanged
    ? prevEffects
    : { ...nextEffects, eventReactions, triggerReactions };
  return {
    ...normalized,
    background: samePart(previous.background, normalized.background)
      ? previous.background
      : normalized.background,
    effects,
    layout: samePart(previous.layout, normalized.layout)
      ? previous.layout
      : normalized.layout,
    customCss:
      previous.customCss === normalized.customCss
        ? previous.customCss
        : normalized.customCss,
  };
}

function resolveKey(id: string, token?: string): string | null {
  ensureHydrated();
  if (id && settingsById[id]) return id;
  if (token && legacySettingsByToken[token]) {
    const migrated = legacySettingsByToken[token]!;
    settingsById = { ...settingsById, [id || token]: migrated };
    persist();
    return id || token;
  }
  return null;
}

export function getOverlaySettings(
  id: string,
  token?: string,
): OverlaySettings {
  const key = resolveKey(id, token);
  if (key && settingsById[key]) return settingsById[key]!;
  return token && legacySettingsByToken[token]
    ? legacySettingsByToken[token]!
    : DEFAULT_OVERLAY_SETTINGS;
}

export function getOverlaySettingsMapRaw(): SettingsMap {
  ensureHydrated();
  return settingsById;
}

export function readOverlaySettings(
  id: string,
  token?: string,
): OverlaySettings {
  return getOverlaySettings(id, token);
}

export function updateOverlaySettingsWith(
  id: string,
  updater: (current: OverlaySettings) => OverlaySettings,
): OverlaySettings {
  ensureHydrated();
  const previous =
    settingsById[id] ??
    (legacySettingsByToken[id]
      ? legacySettingsByToken[id]!
      : DEFAULT_OVERLAY_SETTINGS);
  const next = preserveReferences(
    previous,
    normalizeOverlaySettings(updater(previous)),
  );
  settingsById = { ...settingsById, [id]: next };
  persist();
  notify();
  return next;
}

export function setOverlaySettings(
  id: string,
  settings: OverlaySettings,
): OverlaySettings {
  ensureHydrated();
  const previous = settingsById[id] ?? BLANK_OVERLAY_SETTINGS;
  const next = preserveReferences(previous, normalizeOverlaySettings(settings));
  settingsById = { ...settingsById, [id]: next };
  persist();
  notify();
  return next;
}

export function initializeOverlaySettings(
  id: string,
  settings: OverlaySettings = BLANK_OVERLAY_SETTINGS,
): void {
  ensureHydrated();
  if (settingsById[id]) return;
  const next = normalizeOverlaySettings(settings);
  settingsById = { ...settingsById, [id]: next };
  persist();
}

export function removeOverlaySettings(id: string): void {
  ensureHydrated();
  if (!(id in settingsById)) return;
  const next = { ...settingsById };
  delete next[id];
  settingsById = next;
  persist();
  notify();
}

/** Test helper: reset the in-memory/local overlay settings store. */
export function resetOverlaySettingsStoreForTests(): void {
  settingsById = {};
  legacySettingsByToken = {};
  hydrated = false;
  storageAttached = false;
}
