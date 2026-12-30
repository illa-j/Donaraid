import { describe, expect, it } from 'vitest';
import {
  animationGenerationFormSchema,
  channelFormSchema,
  characterGenerationFormSchema,
  createTestEventFormSchema,
  goLiveFormSchema,
  profileFormSchema,
  triggerFormSchema,
} from './schemas';

describe('Zod form schemas', () => {
  it('validates and trims profile fields', () => {
    const ok = profileFormSchema.safeParse({
      first_name: '  Illa  ',
      last_name: '',
      username: '@illa',
      language_code: 'en',
    });
    expect(ok.success).toBe(true);
    if (ok.success) expect(ok.data.first_name).toBe('Illa');

    const missing = profileFormSchema.safeParse({
      first_name: '   ',
      last_name: '',
      username: '',
      language_code: 'en',
    });
    expect(missing.success).toBe(false);
  });

  it('validates channel IDs and optional avatar URLs', () => {
    const base = {
      platform: 'tiktok_live' as const,
      external_channel_id: '  tt_123  ',
      display_name: '',
      handle: '',
      avatar_url: '',
    };
    const ok = channelFormSchema.safeParse(base);
    expect(ok.success).toBe(true);
    if (ok.success) expect(ok.data.external_channel_id).toBe('tt_123');

    expect(
      channelFormSchema.safeParse({ ...base, external_channel_id: '  ' })
        .success,
    ).toBe(false);
    const badUrl = channelFormSchema.safeParse({
      ...base,
      avatar_url: 'ftp://example.com/a.png',
    });
    expect(badUrl.success).toBe(false);
    if (!badUrl.success) {
      expect(badUrl.error.issues[0]?.message).toMatch(/http/);
    }
    expect(
      channelFormSchema.safeParse({
        ...base,
        avatar_url: 'https://example.com/avatar.png',
      }).success,
    ).toBe(true);
  });

  it('requires a trigger action and valid integer cooldown/priority', () => {
    const base = {
      character_id: 'char_bolt',
      platform: 'tiktok_live' as const,
      event_type: 'gift' as const,
      event_key: 'rose',
      event_name: 'Rose',
      animation_id: '',
      line: '',
      cooldown_seconds: 0,
      priority: 0,
      is_enabled: true,
    };
    const noAction = triggerFormSchema.safeParse(base);
    expect(noAction.success).toBe(false);
    if (!noAction.success) {
      expect(noAction.error.issues[0]?.message).toMatch(
        /Add an animation or a line/,
      );
    }
    expect(
      triggerFormSchema.safeParse({
        ...base,
        animation_id: 'anim_wave',
      }).success,
    ).toBe(true);
    expect(
      triggerFormSchema.safeParse({
        ...base,
        line: 'Hello',
        cooldown_seconds: Number.NaN,
      }).success,
    ).toBe(false);
    expect(
      triggerFormSchema.safeParse({
        ...base,
        line: 'Hello',
        priority: -1,
      }).success,
    ).toBe(false);
  });

  it('validates character/animation generation and go-live forms', () => {
    expect(
      characterGenerationFormSchema.safeParse({ prompt: '', image: null })
        .success,
    ).toBe(false);
    expect(
      characterGenerationFormSchema.safeParse({
        prompt: 'A moon robot',
        image: 'data:image/webp;base64,abc',
      }).success,
    ).toBe(true);
    expect(
      animationGenerationFormSchema.safeParse({
        character_id: '',
        prompt: 'Wave',
      }).success,
    ).toBe(false);
    expect(
      goLiveFormSchema.safeParse({
        channel_id: '',
        overlay_id: '',
        title: '',
      }).success,
    ).toBe(false);
  });

  it('validates conditional test-event fields by platform', () => {
    const tiktok = createTestEventFormSchema('tiktok_live');
    const base = {
      event_type: 'gift' as const,
      event_key: 'rose',
      event_name: 'Rose',
      actor_username: 'viewer',
      external_event_id: '',
      quantity: '1',
      coin_value: '1',
      amount: '',
      currency: 'USD',
    };
    expect(tiktok.safeParse(base).success).toBe(true);
    expect(tiktok.safeParse({ ...base, quantity: '0' }).success).toBe(false);
    expect(tiktok.safeParse({ ...base, quantity: '1.5' }).success).toBe(false);
    expect(tiktok.safeParse({ ...base, coin_value: '-1' }).success).toBe(false);

    const youtube = createTestEventFormSchema('youtube');
    expect(
      youtube.safeParse({
        ...base,
        coin_value: '',
        amount: '5',
        currency: 'USD',
      }).success,
    ).toBe(true);
    expect(
      youtube.safeParse({
        ...base,
        coin_value: '',
        amount: '0',
        currency: 'USD',
      }).success,
    ).toBe(false);
    // Subscription does not require a gift quantity.
    expect(
      youtube.safeParse({
        ...base,
        event_type: 'subscription',
        event_key: 'default',
        quantity: '',
        coin_value: '',
        amount: '',
      }).success,
    ).toBe(true);
  });
});
