import { act, renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import {
  getOverlaySettings,
  resetOverlaySettingsStoreForTests,
} from '../../_lib/overlay-settings-store';
import { useOverlayEditorActions } from './useOverlayEditorActions';

describe('useOverlayEditorActions', () => {
  it('keeps callbacks stable for the same overlay and updates slices by reference', () => {
    resetOverlaySettingsStoreForTests();
    const { result, rerender } = renderHook(
      ({ overlayId }) => useOverlayEditorActions(overlayId),
      { initialProps: { overlayId: 'ovl-a' } },
    );
    const first = result.current;
    rerender({ overlayId: 'ovl-a' });

    for (const key of Object.keys(first) as (keyof typeof first)[]) {
      expect(result.current[key]).toBe(first[key]);
    }

    act(() => result.current.updateBackground({ blur: 5 }));
    const afterBackground = getOverlaySettings('ovl-a');
    expect(afterBackground.background.blur).toBe(5);
    const effectsBefore = afterBackground.effects;
    const layoutBefore = afterBackground.layout;

    act(() => result.current.updateEffects({ intensity: 'high' }));
    const afterEffects = getOverlaySettings('ovl-a');
    expect(afterEffects.effects.intensity).toBe('high');
    expect(afterEffects.background).toBe(afterBackground.background);
    expect(afterEffects.layout).toBe(layoutBefore);

    act(() => result.current.toggleAmbient('stars'));
    const afterAmbient = getOverlaySettings('ovl-a');
    expect(afterAmbient.effects.ambient).toContain('stars');
    act(() => result.current.toggleAmbient('stars'));
    expect(getOverlaySettings('ovl-a').effects.ambient).not.toContain('stars');
    act(() => result.current.toggleAmbient('stars'));
    expect(afterAmbient.background).toBe(afterBackground.background);

    const effectsBeforeLayout = getOverlaySettings('ovl-a').effects;
    act(() => result.current.updateLayout({ characterScale: 1.25 }));
    expect(getOverlaySettings('ovl-a').layout.characterScale).toBe(1.25);
    expect(getOverlaySettings('ovl-a').effects).toBe(effectsBeforeLayout);

    act(() => result.current.updateCustomCss('.obs-bubble { color: red; }'));
    expect(getOverlaySettings('ovl-a').customCss).toContain('.obs-bubble');
    expect(getOverlaySettings('ovl-a').effects).toBe(effectsBeforeLayout);
    expect(getOverlaySettings('ovl-a').background).toBe(
      afterBackground.background,
    );
    expect(effectsBefore).not.toBe(afterEffects.effects);

    rerender({ overlayId: 'ovl-b' });
    expect(result.current.updateBackground).not.toBe(first.updateBackground);
    act(() =>
      result.current.updateBackground({ mode: 'solid', color: '#ffffff' }),
    );
    expect(getOverlaySettings('ovl-b').background.color).toBe('#ffffff');
    expect(getOverlaySettings('ovl-a').background.color).toBe(
      afterBackground.background.color,
    );
  });
});
