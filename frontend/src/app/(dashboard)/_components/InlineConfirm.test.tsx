import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { InlineConfirm } from './InlineConfirm';

describe('InlineConfirm', () => {
  it('opens confirmation, supports cancel and confirms once', async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    render(
      <InlineConfirm
        label="Delete"
        confirmLabel="Delete item"
        onConfirm={onConfirm}
      />,
    );

    await user.click(screen.getByRole('button', { name: 'Delete' }));
    expect(
      screen.getByRole('group', { name: 'Confirm: Delete' }),
    ).toBeVisible();
    expect(screen.getByRole('button', { name: 'Delete item' })).toHaveFocus();

    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('group', { name: 'Confirm: Delete' })).toBeNull();
    expect(onConfirm).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete item' }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Delete' })).toBeVisible();
  });

  it('does not open while disabled', async () => {
    const user = userEvent.setup();
    render(<InlineConfirm label="Delete" disabled onConfirm={vi.fn()} />);
    const button = screen.getByRole('button', { name: 'Delete' });
    expect(button).toBeDisabled();
    await user.click(button);
    expect(screen.queryByRole('group', { name: 'Confirm: Delete' })).toBeNull();
  });
});
