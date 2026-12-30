import { describe, expect, it } from 'vitest';
import {
  BACKGROUND_PRESETS,
  SCENE_THEMES,
  applyTheme,
  VIDEO_SWATCH_STYLE,
  backgroundStyleFor,
  backgroundSwatchStyle,
  createDefaultOverlaySettings,
  createSettingsFromTheme,
  describeOverlaySettings,
  normalizeOverlaySettings,
  reactionSummary,
  resolveEventReaction,
  resolveReactionEffect,
  type OverlayReaction,
} from './scene-config';

describe('overlay scene config', () => {
  it('ships plenty of ready-made presets and themes with unique ids', () => {
    expect(BACKGROUND_PRESETS.length).toBeGreaterThanOrEqual(12);
    expect(SCENE_THEMES.length).toBeGreaterThanOrEqual(10);
    expect(new Set(BACKGROUND_PRESETS.map((item) => item.id)).size).toBe(
      BACKGROUND_PRESETS.length,
    );
    expect(new Set(SCENE_THEMES.map((item) => item.id)).size).toBe(
      SCENE_THEMES.length,
    );
    for (const theme of SCENE_THEMES) {
      expect(theme.ambient.length).toBeGreaterThanOrEqual(0);
      expect(theme.eventReactions.gift.effects.length).toBeGreaterThanOrEqual(
        1,
      );
      // Themes deliberately give subscriptions a varied playlist.
      expect(
        theme.eventReactions.subscription.effects.length,
      ).toBeGreaterThanOrEqual(2);
    }
  });

  it('builds default and themed settings', () => {
    const defaults = createDefaultOverlaySettings();
    expect(defaults.background.mode).toBe('transparent');
    expect(defaults.background.videoUrl).toBe('');
    expect(defaults.background.videoFit).toBe('cover');
    expect(defaults.background.videoLoop).toBe(true);
    expect(defaults.effects.ambient).toEqual([]);
    expect(defaults.effects.eventReactions.gift).toEqual({
      mode: 'single',
      effects: ['confetti'],
    });
    expect(defaults.effects.eventReactions.subscription.effects.length).toBe(3);
    expect(defaults.effects.triggerReactions).toEqual({});
    expect(defaults.layout).toMatchObject({
      showCharacter: true,
      showBubble: true,
      characterScale: 1,
      bubblePosition: 'above',
    });

    const cyber = createSettingsFromTheme('cyber-night');
    expect(cyber.background.mode).toBe('preset');
    expect(cyber.background.presetId).toBe('cyberpunk');
    expect(cyber.effects.ambient).toEqual(['scanlines', 'light-rays']);
    expect(cyber.effects.eventReactions.paid_subscription).toEqual({
      mode: 'cycle',
      effects: ['shake', 'flash', 'ring'],
    });
    expect(createSettingsFromTheme('unknown-theme')).toEqual(defaults);

    const customised = {
      ...cyber,
      effects: {
        ...cyber.effects,
        triggerReactions: {
          trg_tt_rose: {
            mode: 'single' as const,
            effects: ['hearts' as const],
          },
        },
      },
      layout: {
        ...cyber.layout,
        characterScale: 1.4,
        bubblePosition: 'below' as const,
      },
      customCss: '.obs-bubble { color: red; }',
    };
    const themed = applyTheme(
      customised,
      SCENE_THEMES.find((item) => item.id === 'winter-frost')!,
    );
    expect(themed.background.presetId).toBe('frost');
    expect(themed.layout.characterScale).toBe(1.4);
    expect(themed.layout.bubblePosition).toBe('below');
    expect(themed.customCss).toBe('.obs-bubble { color: red; }');
    expect(themed.effects.triggerReactions).toEqual({});
  });

  it('normalises unsafe or malformed imported settings', () => {
    const raw = {
      background: {
        mode: 'video',
        presetId: 'does-not-exist',
        color: 'not-a-color',
        imageUrl: 'javascript:alert(1)',
        imageFit: 'stretch',
        videoUrl: '  https://example.com/bg.mp4  ',
        videoFit: 'contain',
        videoLoop: false,
        blur: 999,
        dim: -50,
      },
      effects: {
        ambient: ['sparkles', 'not-real', 'sparkles', 42],
        intensity: 'extreme',
        accent: 'blue',
        eventReactions: {
          gift: { mode: 'shuffle', effects: ['flash', 'flash', 'nope'] },
          subscription: { effects: [] },
        },
        triggerReactions: {
          trg_ok: { mode: 'cycle', effects: ['hearts', 'sparks'] },
          trg_bad: { mode: 'weird' },
          '   ': { effects: ['flash'] },
        },
      },
      layout: {
        showCharacter: 'yes',
        showBubble: false,
        characterScale: 9,
        bubbleScale: 0.1,
        characterX: -999,
        characterY: 3,
        bubblePosition: 'sideways',
      },
      customCss: 'x'.repeat(10_000),
    };
    const settings = normalizeOverlaySettings(raw);
    expect(settings.background.presetId).toBe('neon-grid');
    expect(settings.background.color).toBe('#0b1324');
    expect(settings.background.mode).toBe('video');
    expect(settings.background.imageFit).toBe('cover');
    expect(settings.background.videoUrl).toBe('https://example.com/bg.mp4');
    expect(settings.background.videoFit).toBe('contain');
    expect(settings.background.videoLoop).toBe(false);
    expect(settings.background.blur).toBe(20);
    expect(settings.background.dim).toBe(0);
    expect(settings.effects.ambient).toEqual(['sparkles']);
    expect(settings.effects.intensity).toBe('medium');
    expect(settings.effects.accent).toBe('#3ef2c8');
    expect(settings.effects.eventReactions).toEqual({
      gift: { mode: 'single', effects: ['flash'] },
      subscription: { mode: 'single', effects: [] },
      paid_subscription: { mode: 'cycle', effects: ['flash', 'spotlight'] },
    });
    expect(settings.effects.triggerReactions).toEqual({
      trg_ok: { mode: 'cycle', effects: ['hearts', 'sparks'] },
    });
    expect(settings.layout).toMatchObject({
      showCharacter: true,
      showBubble: false,
      characterScale: 1.5,
      bubbleScale: 0.8,
      characterX: -25,
      characterY: 3,
      bubblePosition: 'above',
    });
    expect(settings.customCss).toHaveLength(4000);
    expect(normalizeOverlaySettings(null)).toEqual(
      createDefaultOverlaySettings(),
    );
  });

  it('migrates legacy single eventEffects into reaction playlists', () => {
    const legacy = {
      effects: {
        eventEffects: {
          gift: 'flash',
          subscription: 'nope',
          paid_subscription: 'none',
        },
      },
    };
    const settings = normalizeOverlaySettings(legacy);
    expect(settings.effects.eventReactions.gift).toEqual({
      mode: 'single',
      effects: ['flash'],
    });
    // Unknown legacy values fall back to the default playlist.
    expect(settings.effects.eventReactions.subscription).toEqual(
      createDefaultOverlaySettings().effects.eventReactions.subscription,
    );
    // Explicit "none" stays disabled.
    expect(settings.effects.eventReactions.paid_subscription).toEqual({
      mode: 'single',
      effects: [],
    });
    expect(settings.effects.triggerReactions).toEqual({});
  });

  it('resolves per-trigger overrides and type defaults', () => {
    const effects = createDefaultOverlaySettings().effects;
    effects.eventReactions.gift = {
      mode: 'cycle',
      effects: ['sparks', 'hearts'],
    };
    effects.triggerReactions.trg_rose = {
      mode: 'single',
      effects: ['flash'],
    };
    effects.triggerReactions.trg_off = { mode: 'single', effects: [] };

    expect(resolveEventReaction(effects, 'gift', 'trg_rose', 'evt_1', [])).toBe(
      'flash',
    );
    expect(resolveEventReaction(effects, 'gift', 'trg_off', 'evt_1', [])).toBe(
      'none',
    );
    expect(
      resolveEventReaction(effects, 'gift', 'trg_other', 'evt_1', []),
    ).toBe('sparks');
    expect(
      resolveEventReaction(effects, 'gift', 'trg_other', 'evt_2', ['evt_1']),
    ).toBe('hearts');
    expect(
      resolveEventReaction(effects, 'gift', null, 'evt_3', ['evt_1', 'evt_2']),
    ).toBe('sparks');
    expect(
      resolveEventReaction(effects, 'subscription', 'trg_sub', 'evt_1', []),
    ).toBe('sparks');
    expect(
      resolveEventReaction(
        effects,
        'paid_subscription',
        'trg_paid',
        'evt_1',
        [],
      ),
    ).toBe('flash');
  });

  it('cycles and shuffles reaction playlists without repeating the same burst', () => {
    const cycle: OverlayReaction = {
      mode: 'cycle',
      effects: ['sparks', 'hearts', 'ring'],
    };
    expect(resolveReactionEffect(undefined, 'evt_0', [])).toBe('none');
    expect(
      resolveReactionEffect({ mode: 'single', effects: [] }, 'evt_0', []),
    ).toBe('none');
    expect(resolveReactionEffect(cycle, 'evt_0', [])).toBe('sparks');
    expect(resolveReactionEffect(cycle, 'evt_1', ['evt_0'])).toBe('hearts');
    expect(resolveReactionEffect(cycle, 'evt_2', ['evt_0', 'evt_1'])).toBe(
      'ring',
    );
    expect(
      resolveReactionEffect(cycle, 'evt_3', ['evt_0', 'evt_1', 'evt_2']),
    ).toBe('sparks');

    const shuffle: OverlayReaction = {
      mode: 'shuffle',
      effects: ['sparks', 'hearts', 'ring'],
    };
    let previous: string | null = null;
    const previousIds: string[] = [];
    for (let index = 0; index < 24; index += 1) {
      const id = `evt_${index}`;
      const effect = resolveReactionEffect(shuffle, id, previousIds);
      if (previous) expect(effect).not.toBe(previous);
      previous = effect;
      previousIds.push(id);
    }
  });

  it('only renders safe image URLs in scene styles', () => {
    const base = createDefaultOverlaySettings();
    expect(
      backgroundStyleFor({
        ...base.background,
        mode: 'image',
        imageUrl: 'http://example.com/bg.jpg',
      }),
    ).toEqual({});
    const safe = backgroundStyleFor({
      ...base.background,
      mode: 'image',
      imageUrl: 'https://example.com/bg.jpg',
      imageFit: 'contain',
    });
    expect(safe.backgroundImage).toContain('https://example.com/bg.jpg');
    expect(safe.backgroundSize).toBe('contain');
    expect(
      backgroundStyleFor({
        ...base.background,
        mode: 'image',
        imageUrl: 'data:image/webp;base64,abc',
      }).backgroundImage,
    ).toContain('data:image/webp');
  });

  it('renders a decorative swatch for video and empty backgrounds', () => {
    const base = createDefaultOverlaySettings();
    expect(backgroundSwatchStyle(base.background)).not.toEqual(
      VIDEO_SWATCH_STYLE,
    );
    expect(
      backgroundSwatchStyle({
        ...base.background,
        mode: 'video',
        videoUrl: 'idb://media_1',
      }),
    ).toEqual(VIDEO_SWATCH_STYLE);
    expect(
      backgroundSwatchStyle({
        ...base.background,
        mode: 'video',
        videoUrl: '',
      }),
    ).not.toEqual(VIDEO_SWATCH_STYLE);
  });

  it('describes the scene for overlay cards and reaction summaries', () => {
    const settings = createSettingsFromTheme('neon-night');
    expect(describeOverlaySettings(settings)).toBe(
      'Neon grid · 1 ambient effect',
    );
    expect(
      describeOverlaySettings({
        ...settings,
        background: { ...settings.background, mode: 'transparent' },
        customCss: '.obs-bubble { color: red; }',
      }),
    ).toBe('Transparent · 1 ambient effect · custom CSS');
    expect(reactionSummary(undefined)).toBe('No reaction');
    expect(reactionSummary({ mode: 'single', effects: [] })).toBe(
      'No reaction',
    );
    expect(reactionSummary({ mode: 'single', effects: ['hearts'] })).toBe(
      'Rising hearts',
    );
    expect(
      reactionSummary({ mode: 'cycle', effects: ['sparks', 'ring'] }),
    ).toBe('2 effects · Cycle: Spark burst, Shockwave rings');
    expect(
      reactionSummary({ mode: 'shuffle', effects: ['sparks', 'ring'] }),
    ).toBe('2 effects · Shuffle: Spark burst, Shockwave rings');
  });
});
