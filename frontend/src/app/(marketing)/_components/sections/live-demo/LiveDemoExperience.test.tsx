import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { LiveDemoExperience } from './LiveDemoExperience';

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

function statValue(label: string): string {
  return screen.getByText(label).parentElement?.textContent ?? '';
}

describe('LiveDemoExperience', () => {
  beforeEach(() => {
    playMock.mockClear();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('plays the matching GIF clip, updates counters, chat and speech bubble', async () => {
    const user = userEvent.setup();
    render(<LiveDemoExperience />);

    await user.click(
      screen.getByRole('button', {
        name: /Send gift:\s?Rose Blows a kiss 1/,
      }),
    );

    expect(playMock).toHaveBeenCalledWith('kiss');
    expect(screen.getByRole('status')).toHaveTextContent(
      "Dona says: Aww, a rose for me? You're making my LEDs blush.",
    );
    expect(screen.getByText('Mia sent Rose')).toBeInTheDocument();
    expect(statValue('Gifts sent')).toContain('1');
    expect(statValue('Coins tipped')).toContain('1');
    expect(
      screen.getByRole('button', {
        name: /Send gift:\s?Rose Blows a kiss 1/,
      }),
    ).toHaveClass('is-active');

    await user.click(
      screen.getByRole('button', {
        name: /Send gift:\s?Lollipop Happy dance 5/,
      }),
    );

    expect(playMock).toHaveBeenLastCalledWith('dance');
    expect(screen.getByText('Leo sent Lollipop')).toBeInTheDocument();
    expect(statValue('Gifts sent')).toContain('2');
    expect(statValue('Coins tipped')).toContain('6');
  });

  it('clears the toast and bubble after the gift animation duration', () => {
    vi.useFakeTimers();
    render(<LiveDemoExperience />);

    // fireEvent keeps the interaction synchronous while fake timers are active.
    // eslint-disable-next-line testing-library/prefer-user-event
    fireEvent.click(
      screen.getByRole('button', {
        name: /Send gift:\s?Rocket Blast-off \+ remix 500/,
      }),
    );
    expect(playMock).toHaveBeenCalledWith('blast');
    expect(screen.getByText('Kai sent Rocket')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      'Dona says: Blast-off! Somebody catch me!',
    );

    act(() => {
      vi.advanceTimersByTime(3500);
    });

    expect(screen.queryByText('Kai sent Rocket')).toBeNull();
    expect(screen.getByRole('status')).toHaveTextContent('');
  });

  it('toggles the 8-bit sound setting', async () => {
    const user = userEvent.setup();
    render(<LiveDemoExperience />);
    const toggle = screen.getByRole('button', { name: 'SFX OFF' });

    await user.click(toggle);

    expect(screen.getByRole('button', { name: 'SFX ON' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });
});
