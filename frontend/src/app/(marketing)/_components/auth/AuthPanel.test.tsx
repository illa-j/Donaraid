import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { AuthPanel } from './AuthPanel';

describe('AuthPanel', () => {
  it('renders Telegram and Google OAuth links', () => {
    render(<AuthPanel mode="sign-in" />);

    expect(
      screen.getByRole('link', { name: 'Continue with Google' }),
    ).toHaveAttribute('href', '/api/v1/users/auth/google/start');
    expect(
      screen.getByRole('link', { name: 'Continue with Telegram' }),
    ).toHaveAttribute('href', '/api/v1/users/auth/telegram/start');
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

  it('links back to sign in from sign up', () => {
    render(<AuthPanel mode="sign-up" />);

    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/sign-in',
    );
  });
});
