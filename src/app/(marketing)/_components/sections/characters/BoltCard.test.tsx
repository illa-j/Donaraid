import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BoltCard } from './BoltCard';

const { playMock } = vi.hoisted(() => ({ playMock: vi.fn() }));

vi.mock('../../three/useBoltEngine', () => ({
  useBoltEngine: () => ({
    containerRef: { current: null },
    canvasRef: { current: null },
    ready: true,
    failed: false,
    play: playMock,
    setFacing: vi.fn(),
  }),
}));

describe('BoltCard', () => {
  beforeEach(() => {
    playMock.mockClear();
  });

  it('renders the preset card with all 13 action controls', () => {
    render(<BoltCard />);

    expect(
      screen.getByRole('heading', { level: 3, name: 'BOLT' }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole('button')).toHaveLength(13);
    expect(screen.getByRole('status')).toHaveTextContent(
      'Now playing: IDLE FLOAT',
    );
  });

  it('plays the matching clip and highlights the active control', async () => {
    const user = userEvent.setup();
    render(<BoltCard />);

    const dance = screen.getByRole('button', { name: 'Play Happy dance' });
    await user.click(dance);

    expect(playMock).toHaveBeenCalledWith('dance');
    expect(dance).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('status')).toHaveTextContent(
      'Now playing: HAPPY DANCE',
    );

    await user.click(screen.getByRole('button', { name: 'Play 360 SPIN' }));
    expect(playMock).toHaveBeenLastCalledWith('turntable');
    expect(dance).toHaveAttribute('aria-pressed', 'false');
    expect(
      screen.getByRole('button', { name: 'Play 360 SPIN' }),
    ).toHaveAttribute('aria-pressed', 'true');
  });
});
