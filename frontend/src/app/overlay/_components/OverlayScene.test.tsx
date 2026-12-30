/* eslint-disable testing-library/no-node-access -- Decorative aria-hidden layers are asserted by class to match the OBS E2E contract. */
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeLiveEvent,
  makeLiveTrigger,
  makeStreamSession,
} from '@/shared/test/factories';
import {
  toAnimation,
  toCharacter,
  toLiveEvent,
  toLiveTrigger,
  toStreamSession,
} from '@/app/(dashboard)/_lib/api/adapters';
import { createDefaultOverlaySettings } from '../_lib/scene-config';
import { OverlayScene } from './OverlayScene';

const { playMock } = vi.hoisted(() => ({ playMock: vi.fn() }));

vi.mock('@/app/(marketing)/_components/three/useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    ready: true,
    failed: false,
    play: playMock,
    setFacing: vi.fn(),
  }),
}));

describe('OverlayScene', () => {
  beforeEach(() => {
    playMock.mockClear();
  });

  it('shows the idle chip and character when no event is queued', () => {
    render(
      <OverlayScene
        settings={createDefaultOverlaySettings()}
        character={toCharacter(makeCharacter())}
        session={null}
        queued={null}
        trigger={undefined}
        animation={undefined}
        eventEffect="none"
      />,
    );

    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for live session',
    );
    expect(
      screen.getByRole('img', { name: 'Bolt, 3D character' }),
    ).toBeInTheDocument();
    expect(document.querySelector('.obs-bubble')).toBeNull();
  });

  it('renders background layers, speech bubble, animation caption and burst', () => {
    const settings = createDefaultOverlaySettings();
    settings.background = {
      ...settings.background,
      mode: 'gradient',
      dim: 25,
    };
    render(
      <OverlayScene
        settings={settings}
        character={toCharacter(makeCharacter())}
        session={toStreamSession(makeStreamSession({ status: 'live' }))}
        queued={toLiveEvent(
          makeLiveEvent({
            id: 'evt-queued',
            status: 'queued',
            event_name: 'Rose',
            actor_display_name: 'Mira',
          }),
        )}
        trigger={toLiveTrigger(
          makeLiveTrigger({ line: 'Aww, a rose for me?' }),
        )}
        animation={toAnimation(makeAnimation({ name: 'Kiss' }))}
        eventEffect="flash"
      />,
    );

    expect(document.querySelector('.obs-bg')).not.toBeNull();
    expect(document.querySelector('.obs-bg-dim')).toHaveStyle({
      backgroundColor: 'rgba(0, 0, 0, 0.25)',
    });
    expect(screen.getByText('Rose · Mira')).toBeInTheDocument();
    expect(screen.getByText('Aww, a rose for me?')).toBeInTheDocument();
    expect(screen.getByText('Plays animation: Kiss')).toBeInTheDocument();
    expect(document.querySelector('.obs-burst-flash')).not.toBeNull();
    expect(screen.queryByText(/Overlay ready/)).toBeNull();
    expect(screen.queryByText(/waiting for events/)).toBeNull();
  });

  it('shows a line-less trigger caption and the live idle chip', () => {
    const settings = createDefaultOverlaySettings();
    settings.layout = { ...settings.layout, showBubble: false };
    const { rerender } = render(
      <OverlayScene
        settings={settings}
        character={toCharacter(makeCharacter())}
        session={toStreamSession(
          makeStreamSession({ platform: 'youtube', status: 'live' }),
        )}
        queued={null}
        trigger={undefined}
        animation={undefined}
        eventEffect="none"
      />,
    );
    expect(screen.getByRole('status')).toHaveTextContent(
      'Live on YouTube · waiting for events',
    );

    rerender(
      <OverlayScene
        settings={createDefaultOverlaySettings()}
        character={toCharacter(makeCharacter())}
        session={null}
        queued={toLiveEvent(
          makeLiveEvent({ status: 'queued', event_name: 'Rose' }),
        )}
        trigger={toLiveTrigger(makeLiveTrigger({ line: '' }))}
        animation={toAnimation(makeAnimation({ name: 'Kiss' }))}
        eventEffect="none"
      />,
    );
    expect(screen.getByText('Plays animation: Kiss')).toBeInTheDocument();
  });
});
