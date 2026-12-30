import { describe, expect, it } from 'vitest';
import { createDefaultOverlaySettings } from './scene-config';
import { parseImportedOverlayScene } from './scene-import';

describe('parseImportedOverlayScene', () => {
  it('rejects invalid JSON and non-object configs', () => {
    expect(parseImportedOverlayScene('{oops')).toEqual({
      ok: false,
      error: 'That file is not valid JSON.',
    });
    expect(parseImportedOverlayScene('[]')).toEqual({
      ok: false,
      error: 'Scene config must be a JSON object.',
    });
    expect(parseImportedOverlayScene('"hello"')).toEqual({
      ok: false,
      error: 'Scene config must be a JSON object.',
    });
    expect(parseImportedOverlayScene('null')).toEqual({
      ok: false,
      error: 'Scene config must be a JSON object.',
    });
  });

  it('normalizes imported scene settings', () => {
    const result = parseImportedOverlayScene(
      JSON.stringify({
        ...createDefaultOverlaySettings(),
        customCss: '.bubble { color: red; }',
        legacy: 'kept-out-of-settings',
      }),
    );
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.settings.customCss).toBe('.bubble { color: red; }');
      expect(result.settings.version).toBe(1);
      expect(result.settings.background.mode).toBe('transparent');
    }
  });
});
