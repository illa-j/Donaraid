import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeLiveEvent, makeLiveTrigger } from '@/shared/test/factories';
import {
  toAnimation,
  toLiveEvent,
  toLiveTrigger,
} from '@/app/(dashboard)/_lib/api/adapters';
import { toCharacter } from '@/app/(dashboard)/_lib/api/adapters';
import { makeAnimation, makeCharacter } from '@/shared/test/factories';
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
    bubbleSpy(props.queued.id);
    return <actual.OverlayBubble {...props} />;
  });
  return { ...actual, OverlayBubble: OverlayBubbleSpy };
});

const settings = createDefaultOverlaySettings();
const character = toCharacter(makeCharacter());
const trigger = toLiveTrigger(makeLiveTrigger());
const animation = toAnimation(makeAnimation());

describe('OverlayScene memo boundary', () => {
  beforeEach(() => {
    bubbleSpy.mockClear();
  });

  function Harness() {
    const [renders, setRenders] = useState(0);
    const [queued, setQueued] = useState(() =>
      toLiveEvent(makeLiveEvent({ id: 'evt-1', status: 'queued' })),
    );
    return (
      <div>
        <button type="button" onClick={() => setRenders((value) => value + 1)}>
          Parent render {renders}
        </button>
        <button
          type="button"
          onClick={() =>
            setQueued(
              toLiveEvent(makeLiveEvent({ id: 'evt-2', status: 'queued' })),
            )
          }
        >
          New event
        </button>
        <OverlayScene
          settings={settings}
          character={character}
          session={null}
          queued={queued}
          trigger={trigger}
          animation={animation}
          eventEffect="flash"
        />
      </div>
    );
  }

  it('bails out on identical props and re-renders when the queued event changes', async () => {
    const user = userEvent.setup();
    render(<Harness />);
    expect(screen.getByText('Aww, a rose for me?')).toBeInTheDocument();
    expect(bubbleSpy).toHaveBeenCalledWith('evt-1');

    bubbleSpy.mockClear();
    await user.click(screen.getByRole('button', { name: 'Parent render 0' }));
    expect(bubbleSpy).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'New event' }));
    expect(bubbleSpy).toHaveBeenCalledWith('evt-2');
  });
});
