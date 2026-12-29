import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { AuthPanel } from './AuthPanel';

describe('AuthPanel', () => {
  it('renders only Telegram and Google as sign-in options', () => {
    render(<AuthPanel mode="sign-in" />);

    expect(
      screen.getByRole('button', { name: 'Continue with Google' }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Continue with Telegram' }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole('button')).toHaveLength(2);
    expect(
      screen.getByRole('link', { name: 'Create an account' }),
    ).toHaveAttribute('href', '/sign-up');
    expect(
      screen.getByRole('link', { name: 'Terms of Service' }),
    ).toHaveAttribute('href', '/terms');
    expect(
      screen.getByRole('link', { name: 'Privacy Policy' }),
    ).toHaveAttribute('href', '/privacy');
  });

  it('explains that an unconfigured provider is not connected yet', async () => {
    const user = userEvent.setup();
    render(<AuthPanel mode="sign-up" />);

    await user.click(
      screen.getByRole('button', { name: 'Continue with Telegram' }),
    );

    expect(screen.getByRole('status')).toHaveTextContent(
      'Telegram sign-in is not connected yet',
    );
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/sign-in',
    );
  });
});
