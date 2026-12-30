import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeAnimation, makeCharacter } from '@/shared/test/factories';
import { toAnimation, toCharacter } from '@/app/(dashboard)/_lib/api/adapters';
import type { OverlaySceneCue } from '../_lib/cue';
import { createDefaultOverlaySettings } from '../_lib/scene-config';
import { OverlayScene } from './OverlayScene';

const { playMock, bubbleSpy } = vi.hoisted(() => ({
  playMock: vi.fn(),
  bubbleSpy: vi.fn(),
}));

vi.mock('@/app/(marketing)/_components/three/useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    ready: true,
    failed: false,
    clips: ['idle', 'wave'],
    play: playMock,
    setFacing: vi.fn(),
  }),
}));

vi.mock('./OverlayBubble', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./OverlayBubble')>();
  const { memo } = await import('react');
  const OverlayBubbleSpy = memo(function OverlayBubbleSpy(
    props: React.ComponentProps<typeof actual.OverlayBubble>,
  ) {
    bubbleSpy(props.cue.id);
    return <actual.OverlayBubble {...props} />;
  });
  return { ...actual, OverlayBubble: OverlayBubbleSpy };
});

const settings = createDefaultOverlaySettings();
const character = toCharacter(makeCharacter());
const animation = toAnimation(makeAnimation());

function makeCue(id: string): OverlaySceneCue {
  return {
    id,
    meta: 'Rose · Mira',
    line: 'Aww, a rose for me?',
    animation,
    effect: 'flash',
  };
}

describe('OverlayScene memo boundary', () => {
  beforeEach(() => {
    bubbleSpy.mockClear();
  });

  function Harness() {
    const [renders, setRenders] = useState(0);
    const [cue, setCue] = useState<OverlaySceneCue>(() => makeCue('evt-1'));
    return (
      <div>
        <button type="button" onClick={() => setRenders((value) => value + 1)}>
          Parent render {renders}
        </button>
        <button type="button" onClick={() => setCue(makeCue('evt-2'))}>
          New cue
        </button>
        <OverlayScene settings={settings} character={character} cue={cue} />
      </div>
    );
  }

  it('bails out on identical props and re-renders when the cue changes', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    expect(screen.getByText('Aww, a rose for me?')).toBeInTheDocument();
    expect(bubbleSpy).toHaveBeenCalledWith('evt-1');

    bubbleSpy.mockClear();
    await user.click(screen.getByRole('button', { name: 'Parent render 0' }));
    expect(bubbleSpy).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'New cue' }));
    expect(bubbleSpy).toHaveBeenCalledWith('evt-2');
  });
});
