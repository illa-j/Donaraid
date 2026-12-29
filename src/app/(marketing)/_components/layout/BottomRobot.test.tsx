import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BottomRobot } from './BottomRobot';

const { playMock, setFacingMock } = vi.hoisted(() => ({
  playMock: vi.fn(),
  setFacingMock: vi.fn(),
}));

const FACING_RIGHT = Math.PI / 2;
const FACING_LEFT = -Math.PI / 2;

function mockMatchMedia(desktop: boolean, reducedMotion = false) {
  vi.mocked(window.matchMedia).mockImplementation(
    (query: string) =>
      ({
        matches: query === '(min-width: 1024px)' ? desktop : reducedMotion,
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      }) as unknown as MediaQueryList,
  );
}

vi.mock('../three/useBoltEngine', async () => {
  const React = await import('react');
  return {
    useBoltEngine: ({ onReady }: { onReady?: () => void }) => {
      React.useEffect(() => {
        onReady?.();
      }, [onReady]);
      return {
        containerRef: { current: null },
        ready: true,
        failed: false,
        play: playMock,
        setFacing: setFacingMock,
      };
    },
  };
});

describe('BottomRobot', () => {
  beforeEach(() => {
    playMock.mockClear();
    setFacingMock.mockClear();
    vi.useFakeTimers();
    mockMatchMedia(true);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
    mockMatchMedia(false);
  });

  it('renders a decorative companion that faces right and starts walking', () => {
    const { container } = render(<BottomRobot />);
    const root = container.querySelector('.bottom-robot');
    const track = container.querySelector(
      '.bottom-robot__track',
    ) as HTMLElement;

    expect(root).toHaveAttribute('aria-hidden', 'true');
    expect(screen.queryByRole('button')).toBeNull();
    expect(track).toHaveAttribute('data-walking', 'true');
    expect(track).toHaveAttribute('data-direction', 'right');
    expect(track).not.toHaveClass('is-waving');
    expect(track).toHaveTextContent('HELLO!');
    expect(setFacingMock).toHaveBeenCalledWith(FACING_RIGHT, true);
    expect(playMock).toHaveBeenCalledWith('walk', { loop: true });
  });

  it('walks right facing right, turns to wave, then faces left and walks back', () => {
    const innerWidth = Object.getOwnPropertyDescriptor(window, 'innerWidth');
    Object.defineProperty(window, 'innerWidth', {
      configurable: true,
      value: 240,
    });

    const { container } = render(<BottomRobot />);
    const track = container.querySelector(
      '.bottom-robot__track',
    ) as HTMLElement;
    const initialX = Number(
      /translate3d\(([-\d.]+)px/.exec(track.style.transform)?.[1],
    );

    act(() => {
      vi.advanceTimersByTime(5000);
    });

    const beforeEdgeX = Number(
      /translate3d\(([-\d.]+)px/.exec(track.style.transform)?.[1],
    );
    expect(beforeEdgeX).toBeGreaterThan(initialX + 150);
    expect(track).toHaveAttribute('data-direction', 'right');
    expect(track).toHaveAttribute('data-walking', 'true');

    // Reach the right edge: stop and turn to face the viewer first.
    act(() => {
      vi.advanceTimersByTime(300);
    });
    const atRightEdge = track.style.transform;
    expect(atRightEdge).toContain('228px');
    expect(track).not.toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(setFacingMock).toHaveBeenLastCalledWith(0);

    // Face the viewer, then wave hello while staying put.
    act(() => {
      vi.advanceTimersByTime(300);
    });
    expect(track).toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(playMock).toHaveBeenLastCalledWith('wave');

    act(() => {
      vi.advanceTimersByTime(2000);
    });
    expect(track.style.transform).toBe(atRightEdge);
    expect(track).toHaveClass('is-waving');

    // Wave finished: turn to face left before walking.
    act(() => {
      vi.advanceTimersByTime(1600);
    });
    expect(track).not.toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(track).toHaveAttribute('data-direction', 'left');
    expect(setFacingMock).toHaveBeenLastCalledWith(FACING_LEFT);
    expect(track.style.transform).toBe(atRightEdge);

    // Walk back toward the left edge.
    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(track).toHaveAttribute('data-walking', 'true');
    expect(track).toHaveAttribute('data-direction', 'left');
    expect(playMock).toHaveBeenLastCalledWith('walk', { loop: true });
    const leftwardX = Number(
      /translate3d\(([-\d.]+)px/.exec(track.style.transform)?.[1],
    );
    expect(leftwardX).toBeLessThan(228);

    act(() => {
      vi.advanceTimersByTime(600);
    });
    const furtherLeftX = Number(
      /translate3d\(([-\d.]+)px/.exec(track.style.transform)?.[1],
    );
    expect(furtherLeftX).toBeLessThan(leftwardX);

    // Reach the left edge: stop, face the viewer and wave again.
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(track.style.transform).toContain('12px');
    expect(track).toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(track).toHaveAttribute('data-direction', 'left');
    expect(playMock).toHaveBeenLastCalledWith('wave');
    expect(setFacingMock).toHaveBeenLastCalledWith(0);

    // Wave ends, turn to face right.
    act(() => {
      vi.advanceTimersByTime(3500);
    });
    expect(track).not.toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(track).toHaveAttribute('data-direction', 'right');
    expect(setFacingMock).toHaveBeenLastCalledWith(FACING_RIGHT);

    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(track).toHaveAttribute('data-direction', 'right');
    expect(track).toHaveAttribute('data-walking', 'true');
    expect(playMock).toHaveBeenLastCalledWith('walk', { loop: true });

    if (innerWidth) Object.defineProperty(window, 'innerWidth', innerWidth);
  });

  it('periodically stops to perform a random emote, avoiding repeats', () => {
    vi.spyOn(Math, 'random').mockReturnValue(0);
    const { container } = render(<BottomRobot />);
    const track = container.querySelector(
      '.bottom-robot__track',
    ) as HTMLElement;

    act(() => {
      vi.advanceTimersByTime(5400);
    });
    expect(track).toHaveAttribute('data-walking', 'true');
    expect(track).not.toHaveClass('is-emoting');

    // Random delay is minimal (5.5s), then Bolt turns to the viewer (320ms).
    act(() => {
      vi.advanceTimersByTime(500);
    });
    expect(track).toHaveClass('is-emoting');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(setFacingMock).toHaveBeenLastCalledWith(0);
    expect(playMock).toHaveBeenLastCalledWith('dance');

    const stoppedX = track.style.transform;

    act(() => {
      vi.advanceTimersByTime(2500);
    });
    expect(track).toHaveClass('is-emoting');
    expect(track.style.transform).toBe(stoppedX);

    // Dance finishes, Bolt turns back to the right and resumes the walk.
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(track).not.toHaveClass('is-emoting');
    expect(track).toHaveAttribute('data-walking', 'true');
    expect(track).toHaveAttribute('data-direction', 'right');
    expect(setFacingMock).toHaveBeenLastCalledWith(FACING_RIGHT);
    expect(playMock).toHaveBeenLastCalledWith('walk', { loop: true });
    expect(track.style.transform).not.toBe(stoppedX);

    // The next random pick would repeat "dance", so it falls through to "cheer".
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(track).toHaveClass('is-emoting');
    expect(playMock).toHaveBeenLastCalledWith('cheer');
  });

  it('does not render on small screens', () => {
    mockMatchMedia(false);
    const { container } = render(<BottomRobot />);

    expect(container.firstChild).toBeNull();
    expect(playMock).not.toHaveBeenCalled();
    expect(setFacingMock).not.toHaveBeenCalled();
  });

  it('renders only the static cutout when reduced motion is preferred', () => {
    mockMatchMedia(true, true);
    const { container } = render(<BottomRobot />);
    const track = container.querySelector(
      '.bottom-robot__track',
    ) as HTMLElement;

    expect(track).toHaveAttribute('data-walking', 'false');
    expect(container.querySelector('.bolt-figure')).toBeNull();
    expect(container.querySelector('img')?.getAttribute('src')).toContain(
      'bolt-cutout.webp',
    );
    expect(playMock).not.toHaveBeenCalled();
    expect(setFacingMock).not.toHaveBeenCalled();

    act(() => {
      vi.advanceTimersByTime(20000);
    });

    expect(track).not.toHaveClass('is-waving');
    expect(track).toHaveAttribute('data-walking', 'false');
    expect(playMock).not.toHaveBeenCalled();
  });
});
