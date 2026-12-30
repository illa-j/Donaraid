import { act, render, screen, waitFor } from '@testing-library/react';
import { useEffect } from 'react';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  getOverlaySettings,
  resetOverlaySettingsStoreForTests,
  updateOverlaySettingsWith,
} from './overlay-settings-store';
import {
  useOverlayBackground,
  useOverlayCustomCss,
  useOverlayEffects,
  useOverlayLayout,
  useOverlaySummary,
} from './selectors';

const counts = {
  background: 0,
  layout: 0,
  effects: 0,
  customCss: 0,
  summary: 0,
};

function BackgroundProbe() {
  const background = useOverlayBackground('ovl_test');
  useEffect(() => {
    counts.background += 1;
  });
  return <span>background {background.blur}</span>;
}

function LayoutProbe() {
  const layout = useOverlayLayout('ovl_test');
  useEffect(() => {
    counts.layout += 1;
  });
  return <span>layout {layout.characterScale}</span>;
}

function EffectsProbe() {
  const effects = useOverlayEffects('ovl_test');
  useEffect(() => {
    counts.effects += 1;
  });
  return <span>effects {effects.intensity}</span>;
}

function CustomCssProbe() {
  const customCss = useOverlayCustomCss('ovl_test');
  useEffect(() => {
    counts.customCss += 1;
  });
  return <span>css {customCss.length}</span>;
}

function SummaryProbe() {
  const summary = useOverlaySummary('ovl_test');
  useEffect(() => {
    counts.summary += 1;
  });
  return <span>summary {summary}</span>;
}

function resetCounts() {
  for (const key of Object.keys(counts) as (keyof typeof counts)[]) {
    counts[key] = 0;
  }
}

describe('overlay settings isolation', () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetOverlaySettingsStoreForTests();
    resetCounts();
  });

  it('re-renders only the changed settings slice', async () => {
    render(
      <>
        <BackgroundProbe />
        <LayoutProbe />
        <EffectsProbe />
        <CustomCssProbe />
        <SummaryProbe />
      </>,
    );
    await waitFor(() => {
      expect(counts.background).toBe(1);
      expect(counts.layout).toBe(1);
      expect(counts.effects).toBe(1);
      expect(counts.customCss).toBe(1);
      expect(counts.summary).toBe(1);
    });
    resetCounts();

    act(() => {
      updateOverlaySettingsWith('ovl_test', (current) => ({
        ...current,
        background: { ...current.background, blur: 7 },
      }));
    });
    await waitFor(() => expect(counts.background).toBe(1));
    expect(counts.layout).toBe(0);
    expect(counts.effects).toBe(0);
    expect(counts.customCss).toBe(0);
    expect(counts.summary).toBe(0);
    expect(
      JSON.parse(
        window.localStorage.getItem('donaraid_overlay_settings_v1') ?? '{}',
      ),
    ).toHaveProperty('ovl_test.background.blur', 7);

    act(() => {
      updateOverlaySettingsWith('ovl_test', (current) => ({
        ...current,
        layout: { ...current.layout, characterScale: 1.25 },
      }));
    });
    await waitFor(() => expect(counts.layout).toBe(1));
    expect(counts.background).toBe(1);
    expect(counts.effects).toBe(0);
    expect(counts.customCss).toBe(0);
    expect(counts.summary).toBe(0);
    expect(getOverlaySettings('ovl_test').background.blur).toBe(7);

    act(() => {
      updateOverlaySettingsWith('ovl_test', (current) => ({
        ...current,
        effects: { ...current.effects, intensity: 'high' },
      }));
    });
    await waitFor(() => expect(counts.effects).toBe(1));
    expect(counts.background).toBe(1);
    expect(counts.layout).toBe(1);
    expect(counts.customCss).toBe(0);
    expect(counts.summary).toBe(0);
    expect(getOverlaySettings('ovl_test').layout.characterScale).toBe(1.25);

    act(() => {
      updateOverlaySettingsWith('ovl_test', (current) => ({
        ...current,
        customCss: '.obs-bubble { color: red; }',
      }));
    });
    await waitFor(() => expect(counts.customCss).toBe(1));
    expect(counts.summary).toBe(1);
    expect(counts.background).toBe(1);
    expect(counts.layout).toBe(1);
    expect(counts.effects).toBe(1);
    expect(screen.getByText(/summary .*custom CSS/)).toBeInTheDocument();

    act(() => {
      updateOverlaySettingsWith('ovl_other', (current) => ({
        ...current,
        background: { ...current.background, blur: 12 },
      }));
    });
    expect(counts.background).toBe(1);
    expect(counts.layout).toBe(1);
    expect(counts.effects).toBe(1);
    expect(counts.customCss).toBe(1);
    expect(counts.summary).toBe(1);
  });
});
