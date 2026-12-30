import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { CostCalculator } from './CostCalculator';

describe('CostCalculator', () => {
  it('starts at the default eight hours and $187 estimate', () => {
    render(<CostCalculator />);

    expect(screen.getByText('$187')).toBeInTheDocument();
    expect(screen.getByText('~2,080 live minutes / month')).toBeInTheDocument();
    expect(screen.getByLabelText('Hours live per week')).toHaveValue('8');
  });

  it('recalculates when a preset is picked', async () => {
    const user = userEvent.setup();
    render(<CostCalculator />);

    await user.click(screen.getByRole('button', { name: 'Non-stop · 30h' }));

    expect(screen.getByText('$702')).toBeInTheDocument();
    expect(screen.getByText('~7,800 live minutes / month')).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Non-stop · 30h' }),
    ).toHaveAttribute('aria-pressed', 'true');
  });

  it('recalculates from the range slider', () => {
    render(<CostCalculator />);
    const slider = screen.getByLabelText('Hours live per week');

    // Range inputs have no userEvent equivalent for setting an arbitrary value.
    // eslint-disable-next-line testing-library/prefer-user-event
    fireEvent.change(slider, { target: { value: '1' } });

    expect(screen.getByText('$23')).toBeInTheDocument();
    expect(slider).toHaveAttribute('aria-valuetext', '1 hours per week');
  });
});
