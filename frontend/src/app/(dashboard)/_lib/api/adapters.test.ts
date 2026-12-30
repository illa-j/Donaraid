import { describe, expect, it } from 'vitest';
import { createSettingsFromTheme } from '@/app/overlay/_lib/scene-config';
import {
  makeAnimation,
  makeCharacter,
  makeCollection,
  makeGeneration,
  makeGenerationOptions,
  makeLiveChannel,
  makeLiveEvent,
  makeLiveTrigger,
  makeOverlay,
  makePayment,
  makeTransaction,
  makeUser,
  makeWallet,
} from '@/shared/test/factories';
import {
  resetOverlaySettingsStoreForTests,
  setOverlaySettings,
} from '../overlay-settings-store';
import {
  toAnimation,
  toCharacter,
  toCollection,
  toGeneration,
  toGenerationOptions,
  toLiveChannel,
  toLiveEvent,
  toLiveTrigger,
  toOverlay,
  toPayment,
  toTransaction,
  toUser,
  toWallet,
} from './adapters';

describe('DTO adapters', () => {
  it('maps identity flags and nullable dates', () => {
    const user = toUser(
      makeUser({
        telegram_id: null,
        google_sub: 'google-1',
        google_email: 'dev@example.com',
        created_at: null,
      }),
    );
    expect(user).toMatchObject({
      telegram_linked: false,
      google_linked: true,
      google_email: 'dev@example.com',
      created_at: '',
    });

    expect(toWallet(makeWallet({ updated_at: null })).updated_at).toBe(
      makeWallet().created_at,
    );
    expect(toCharacter(makeCharacter({ description: null }))).toMatchObject({
      description: null,
      updated_at: makeCharacter().updated_at,
    });
    expect(toCharacter(makeCharacter())).toMatchObject({
      rig_fbx_url: 'https://cdn.donaraid.example/characters/bolt.fbx',
      rigged_model_url:
        'https://cdn.donaraid.example/characters/bolt-rigged.glb',
      is_rigged: true,
    });
    expect(
      toAnimation(
        makeAnimation({
          duration_ms: null,
          clip_name: 'spin_kick',
          is_loop: true,
        }),
      ),
    ).toMatchObject({
      duration_ms: null,
      clip_name: 'spin_kick',
      is_loop: true,
    });
  });

  it('maps collections, generations, transactions and payments', () => {
    expect(
      toCollection(makeCollection({ character_ids: ['a', 'b'] })),
    ).toMatchObject({ character_ids: ['a', 'b'] });
    expect(
      toGeneration(
        makeGeneration({
          prompt: null,
          status: 'queued',
          completed_at: null,
          progress: 42,
          stage: 'rigging',
          clip_name: 'dance_loop',
          is_loop: true,
          duration_seconds: 5,
          result: { rig: { ok: false, seed: 7, error: 'No hands' } },
        }),
      ),
    ).toMatchObject({
      prompt: '',
      status: 'queued',
      completed_at: null,
      progress: 42,
      stage: 'rigging',
      clip_name: 'dance_loop',
      is_loop: true,
      duration_seconds: 5,
      result: { rig: { ok: false, seed: 7, error: 'No hands' } },
    });
    expect(toGenerationOptions(makeGenerationOptions())).toMatchObject({
      animation_cost_credits: 25,
      animation_duration_seconds: { min: 2, max: 10, default: 3 },
      max_clip_name_length: 40,
    });
    expect(toTransaction(makeTransaction({ amount: -10 }))).toMatchObject({
      amount: -10,
      type: 'bonus',
    });
    expect(
      toPayment(makePayment({ status: 'pending', payment_link: null })),
    ).toMatchObject({ status: 'pending', payment_link: null });
  });

  it('maps live resources and converts decimal event amounts', () => {
    expect(toLiveChannel(makeLiveChannel())).toMatchObject({
      platform: 'tiktok_live',
      is_active: true,
    });
    expect(
      toOverlay(makeOverlay({ ingest_token: 'secret-token' })),
    ).toMatchObject({
      channel_id: 'chan-1',
      ingest_token: 'secret-token',
    });
    expect(toLiveTrigger(makeLiveTrigger({ line: null }))).toMatchObject({
      line: null,
      queue_ttl_seconds: 60,
    });
    expect(
      toLiveEvent(makeLiveEvent({ amount: '12.50', currency: 'USD' })),
    ).toMatchObject({ amount: 12.5, currency: 'USD', overlay_id: 'ovl-1' });
    expect(
      toLiveEvent(makeLiveEvent({ amount: 'not-a-number' })).amount,
    ).toBeNull();
  });

  it('merges local scene settings into an overlay record', () => {
    resetOverlaySettingsStoreForTests();
    window.localStorage.clear();
    const dto = makeOverlay();
    const settings = createSettingsFromTheme('cyber-night');
    setOverlaySettings(dto.id, settings);
    expect(toOverlay(dto).settings.background.presetId).toBe('cyberpunk');
    resetOverlaySettingsStoreForTests();
  });
});
