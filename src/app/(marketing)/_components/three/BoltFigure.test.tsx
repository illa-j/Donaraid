import { createRef } from 'react';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BoltFigure, type BoltFigureHandle } from './BoltFigure';

const { engineState, playMock, setFacingMock } = vi.hoisted(() => ({
  engineState: { ready: true, failed: false },
  playMock: vi.fn(),
  setFacingMock: vi.fn(),
}));

vi.mock('./useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    canvasRef: { current: null },
    ready: engineState.ready,
    failed: engineState.failed,
    play: playMock,
    setFacing: setFacingMock,
  }),
}));

describe('BoltFigure', () => {
  beforeEach(() => {
    engineState.ready = true;
    engineState.failed = false;
    playMock.mockClear();
    setFacingMock.mockClear();
  });

  it('cycles through clickClips by click and keyboard', async () => {
    const user = userEvent.setup();
    render(<BoltFigure clickClips={['wave', 'cheer']} ariaLabel="Bolt" />);

    const figure = screen.getByRole('button', { name: 'Bolt' });
    expect(figure).toHaveAttribute('data-ready', 'true');

    await user.click(figure);
    await user.click(figure);
    await user.click(figure);
    expect(playMock.mock.calls.map(([clip]) => clip)).toEqual([
      'wave',
      'cheer',
      'wave',
    ]);

    figure.focus();
    await user.keyboard('{Enter}');
    expect(playMock).toHaveBeenLastCalledWith('cheer');
  });

  it('stays hidden from assistive tech when decorative', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <BoltFigure decorative clickClips={['wave']} />,
    );

    const figure = container.firstElementChild as HTMLElement;
    expect(figure).toHaveAttribute('aria-hidden', 'true');
    expect(screen.queryByRole('button')).toBeNull();

    await user.click(figure);
    expect(playMock).not.toHaveBeenCalled();
  });

  it('exposes an imperative play handle to parent components', () => {
    const controller = createRef<BoltFigureHandle>();
    render(<BoltFigure decorative controllerRef={controller} />);

    act(() => {
      controller.current?.play('walk', { loop: true });
      controller.current?.setFacing(Math.PI / 2, true);
    });

    expect(playMock).toHaveBeenCalledWith('walk', { loop: true });
    expect(setFacingMock).toHaveBeenCalledWith(Math.PI / 2, true);
  });

  it('falls back to a non-interactive image when the engine fails', () => {
    engineState.ready = false;
    engineState.failed = true;
    render(<BoltFigure clickClips={['wave']} ariaLabel="Bolt" />);

    const figure = screen.getByRole('img', { name: 'Bolt' });
    expect(figure).toHaveAttribute('data-state', 'error');
    expect(screen.queryByRole('button')).toBeNull();
  });
});
