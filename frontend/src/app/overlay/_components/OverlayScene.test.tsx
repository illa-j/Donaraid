/* eslint-disable testing-library/no-node-access -- Decorative aria-hidden layers are asserted by class to match the OBS E2E contract. */
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeAnimation, makeCharacter } from '@/shared/test/factories';
import { toAnimation, toCharacter } from '@/app/(dashboard)/_lib/api/adapters';
import { createDefaultOverlaySettings } from '../_lib/scene-config';
import { OverlayScene } from './OverlayScene';

const { playMock, engineClips } = vi.hoisted(() => ({
  playMock: vi.fn(),
  engineClips: ['idle', 'wave', 'spin_kick'],
}));

vi.mock('@/app/(marketing)/_components/three/useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    ready: true,
    failed: false,
    clips: engineClips,
    play: playMock,
    setFacing: vi.fn(),
  }),
}));

describe('OverlayScene', () => {
  beforeEach(() => {
    playMock.mockClear();
  });

  it('shows the idle chip and character when no cue is active', () => {
    render(
      <OverlayScene
        settings={createDefaultOverlaySettings()}
        character={toCharacter(makeCharacter())}
        cue={null}
      />,
    );

    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for events',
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
        cue={{
          id: 'cue-1',
          meta: 'Rose · Mira',
          line: 'Aww, a rose for me?',
          animation: toAnimation(makeAnimation({ name: 'Kiss' })),
          effect: 'flash',
        }}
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

  it('shows an animation-only caption and restores the idle chip', () => {
    const settings = createDefaultOverlaySettings();
    const { rerender } = render(
      <OverlayScene
        settings={settings}
        character={toCharacter(makeCharacter())}
        cue={null}
      />,
    );
    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for events',
    );

    rerender(
      <OverlayScene
        settings={settings}
        character={toCharacter(makeCharacter())}
        cue={{
          id: 'cue-2',
          meta: null,
          line: null,
          animation: toAnimation(makeAnimation({ name: 'Kiss' })),
          effect: 'none',
        }}
      />,
    );
    expect(screen.getByText('Plays animation: Kiss')).toBeInTheDocument();
    expect(screen.queryByRole('status')).toBeNull();

    rerender(
      <OverlayScene
        settings={settings}
        character={toCharacter(makeCharacter())}
        cue={null}
      />,
    );
    expect(screen.getByRole('status')).toHaveTextContent(
      'Overlay ready · waiting for events',
    );
  });

  it('plays arbitrary clip_name clips and reports loaded engine clips', () => {
    const onClipsChange = vi.fn();
    const onClipFinished = vi.fn();
    render(
      <OverlayScene
        settings={createDefaultOverlaySettings()}
        character={toCharacter(makeCharacter())}
        cue={{
          id: 'cue-custom',
          meta: null,
          line: null,
          animation: toAnimation(
            makeAnimation({ name: 'Spin kick', clip_name: 'spin_kick' }),
          ),
          effect: 'none',
        }}
        onClipsChange={onClipsChange}
        onClipFinished={onClipFinished}
      />,
    );
    expect(playMock).toHaveBeenCalledWith('spin_kick');
    expect(onClipsChange).toHaveBeenCalledWith(engineClips);
    expect(screen.getByText('Plays animation: Spin kick')).toBeInTheDocument();
  });
});
