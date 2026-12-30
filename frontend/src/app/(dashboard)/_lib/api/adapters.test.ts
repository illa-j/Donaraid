import { describe, expect, it } from 'vitest';
import { createSettingsFromTheme } from '@/app/overlay/_lib/scene-config';
import {
  makeAnimation,
  makeCharacter,
  makeCollection,
  makeGeneration,
  makeLiveChannel,
  makeLiveEvent,
  makeLiveTrigger,
  makeOverlay,
  makePayment,
  makeStreamSession,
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
  toLiveChannel,
  toLiveEvent,
  toLiveTrigger,
  toOverlay,
  toPayment,
  toStreamSession,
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
    expect(
      toAnimation(makeAnimation({ duration_ms: null })).duration_ms,
    ).toBeNull();
  });

  it('maps collections, generations, transactions and payments', () => {
    expect(
      toCollection(makeCollection({ character_ids: ['a', 'b'] })),
    ).toMatchObject({ character_ids: ['a', 'b'] });
    expect(
      toGeneration(
        makeGeneration({ prompt: null, status: 'queued', completed_at: null }),
      ),
    ).toMatchObject({ prompt: '', status: 'queued', completed_at: null });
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
    expect(toStreamSession(makeStreamSession())).toMatchObject({
      status: 'ended',
      started_at: makeStreamSession().started_at,
    });
    expect(toLiveTrigger(makeLiveTrigger({ line: null }))).toMatchObject({
      line: null,
      cooldown_seconds: 0,
    });
    expect(
      toLiveEvent(makeLiveEvent({ amount: '12.50', currency: 'USD' })),
    ).toMatchObject({ amount: 12.5, currency: 'USD' });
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
