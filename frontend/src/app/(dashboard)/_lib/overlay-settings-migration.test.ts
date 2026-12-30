import { beforeEach, describe, expect, it } from 'vitest';
import { createSettingsFromTheme } from '@/app/overlay/_lib/scene-config';
import {
  getOverlaySettings,
  resetOverlaySettingsStoreForTests,
  updateOverlaySettingsWith,
} from './overlay-settings-store';

const LEGACY_TOKEN = 'legacy-token-'.padEnd(64, 'a');

describe('overlay settings migration', () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetOverlaySettingsStoreForTests();
  });

  it('migrates legacy dashboard overlay settings by token once', () => {
    const legacySettings = createSettingsFromTheme('cozy-studio');
    window.localStorage.setItem(
      'donaraid_dashboard_v1',
      JSON.stringify({
        version: 1,
        overlays: [
          {
            id: 'ovl_legacy',
            token: LEGACY_TOKEN,
            settings: legacySettings,
          },
        ],
      }),
    );

    const migrated = getOverlaySettings('api-overlay-id', LEGACY_TOKEN);
    expect(migrated.background.presetId).toBe(
      legacySettings.background.presetId,
    );
    expect(migrated.effects.accent).toBe(legacySettings.effects.accent);

    updateOverlaySettingsWith('api-overlay-id', (current) => ({
      ...current,
      customCss: '.obs-bubble { opacity: 0.9; }',
    }));
    resetOverlaySettingsStoreForTests();
    expect(getOverlaySettings('api-overlay-id').customCss).toBe(
      '.obs-bubble { opacity: 0.9; }',
    );
  });

  it('normalizes unknown persisted settings and keeps defaults', () => {
    window.localStorage.setItem(
      'donaraid_overlay_settings_v1',
      JSON.stringify({
        'ovl-1': {
          version: 1,
          background: { mode: 'unknown-mode', blur: 999 },
          effects: { ambient: ['sparkles', 'not-real'], intensity: 'nope' },
          layout: { characterScale: -5 },
        },
      }),
    );
    const settings = getOverlaySettings('ovl-1');
    expect(settings.background.mode).toBe('transparent');
    expect(settings.background.blur).toBe(20);
    expect(settings.effects.ambient).toEqual(['sparkles']);
    expect(settings.effects.intensity).toBe('medium');
    expect(settings.layout.characterScale).toBe(0.6);
  });
});
