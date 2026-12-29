import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { WaitlistForm } from './WaitlistForm';

describe('WaitlistForm', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it('shows an error and focuses the input for an invalid email', async () => {
    const user = userEvent.setup();
    render(<WaitlistForm />);

    await user.type(screen.getByLabelText('Email address'), 'not-an-email');
    await user.click(screen.getByRole('button', { name: 'Get early access' }));

    expect(screen.getByRole('alert')).toHaveTextContent(
      "Hmm, that email doesn't look right",
    );
    expect(screen.getByLabelText('Email address')).toHaveAttribute(
      'aria-invalid',
      'true',
    );
    expect(screen.getByLabelText('Email address')).toHaveFocus();
    expect(window.localStorage.getItem('donaraid_waitlist')).toBeNull();
  });

  it('confirms a valid signup and stores it locally', async () => {
    const user = userEvent.setup();
    render(<WaitlistForm />);

    await user.type(
      screen.getByLabelText('Email address'),
      'pixel@donaraid.com',
    );
    await user.click(screen.getByRole('button', { name: 'Get early access' }));

    expect(screen.getByRole('status')).toHaveTextContent("YOU'RE ON THE LIST!");
    expect(screen.getByRole('status')).toHaveTextContent('pixel@donaraid.com');
    expect(
      screen.getByText("One email at launch. That's the whole deal."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Get early access' }),
    ).toBeNull();

    const stored = JSON.parse(
      window.localStorage.getItem('donaraid_waitlist') ?? '[]',
    ) as Array<{ email: string; at: string }>;
    expect(stored).toHaveLength(1);
    expect(stored[0]?.email).toBe('pixel@donaraid.com');
  });

  it('clears the error state while the user edits the email', async () => {
    const user = userEvent.setup();
    render(<WaitlistForm />);
    const input = screen.getByLabelText('Email address');

    await user.type(input, 'bad');
    await user.click(screen.getByRole('button', { name: 'Get early access' }));
    expect(screen.getByRole('alert')).toBeInTheDocument();

    await user.type(input, '@donaraid.com');
    expect(screen.queryByRole('alert')).toBeNull();
    expect(input).toHaveAttribute('aria-invalid', 'false');
  });
});
