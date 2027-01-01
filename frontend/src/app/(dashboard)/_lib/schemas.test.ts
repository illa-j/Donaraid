import { describe, expect, it } from 'vitest';
import {
  animationGenerationFormSchema,
  animationPromptFormSchema,
  channelFormSchema,
  characterGenerationFormSchema,
  createTestEventFormSchema,
  overlayFormSchema,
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

  it('requires a trigger action and valid integer queue TTL/priority', () => {
    const base = {
      character_id: 'char_bolt',
      platform: 'tiktok_live' as const,
      event_type: 'gift' as const,
      event_key: 'rose',
      event_name: 'Rose',
      animation_id: '',
      line: '',
      queue_ttl_seconds: 60,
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
        queue_ttl_seconds: Number.NaN,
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

  it('validates character/animation generation and overlay forms', () => {
    expect(
      characterGenerationFormSchema.safeParse({
        provider: 'hunyuan',
        prompt: '',
        image: null,
      }).success,
    ).toBe(false);
    expect(
      characterGenerationFormSchema.safeParse({
        provider: 'hunyuan',
        prompt: 'A moon robot',
        image: 'data:image/webp;base64,abc',
      }).success,
    ).toBe(true);
    expect(
      characterGenerationFormSchema.safeParse({
        provider: 'hy3d36',
        prompt: 'A moon robot',
        image: 'data:image/webp;base64,abc',
      }).success,
    ).toBe(false);
    expect(
      characterGenerationFormSchema.safeParse({
        provider: 'other',
        prompt: 'A moon robot',
        image: 'data:image/webp;base64,abc',
      }).success,
    ).toBe(false);
    const animationBase = {
      prompt: 'Jump for joy',
      duration_seconds: 3,
      clip_name: 'jump_for_joy',
      is_loop: false,
    };
    expect(
      animationGenerationFormSchema.safeParse({
        character_id: '',
        ...animationBase,
      }).success,
    ).toBe(false);
    expect(
      animationGenerationFormSchema.safeParse({
        character_id: 'char-1',
        ...animationBase,
      }).success,
    ).toBe(true);
    expect(
      animationPromptFormSchema.safeParse({
        ...animationBase,
        clip_name: 'Bad Clip!',
      }).success,
    ).toBe(false);
    expect(
      animationPromptFormSchema.safeParse({
        ...animationBase,
        duration_seconds: 11,
      }).success,
    ).toBe(false);
    expect(
      overlayFormSchema.safeParse({
        character_id: 'char_bolt',
        channel_id: '',
      }).success,
    ).toBe(false);
    expect(
      overlayFormSchema.safeParse({
        character_id: 'char_bolt',
        channel_id: 'chan_1',
      }).success,
    ).toBe(true);
  });

  it('validates test-event fields and requires amount/currency together', () => {
    const schema = createTestEventFormSchema();
    const base = {
      event_type: 'gift' as const,
      event_key: 'rose',
      event_name: 'Rose',
      actor_username: 'viewer',
      external_event_id: '',
      quantity: '1',
      coin_value: '1',
      amount: '',
      currency: '',
    };
    expect(schema.safeParse(base).success).toBe(true);
    expect(schema.safeParse({ ...base, quantity: '0' }).success).toBe(false);
    expect(schema.safeParse({ ...base, quantity: '1.5' }).success).toBe(false);
    expect(schema.safeParse({ ...base, coin_value: '-1' }).success).toBe(false);
    expect(
      schema.safeParse({
        ...base,
        coin_value: '',
        amount: '5',
        currency: 'USD',
      }).success,
    ).toBe(true);
    expect(
      schema.safeParse({
        ...base,
        coin_value: '',
        amount: '5',
        currency: '',
      }).success,
    ).toBe(false);
    expect(
      schema.safeParse({
        ...base,
        coin_value: '',
        amount: '',
        currency: 'USD',
      }).success,
    ).toBe(false);
    expect(
      schema.safeParse({
        ...base,
        event_type: 'follow',
        event_key: 'follow',
        quantity: '',
        coin_value: '',
      }).success,
    ).toBe(true);
    expect(
      schema.safeParse({
        ...base,
        event_type: 'paid_follow',
        event_key: 'paid_follow',
        quantity: '',
        coin_value: '',
      }).success,
    ).toBe(true);
  });
});
