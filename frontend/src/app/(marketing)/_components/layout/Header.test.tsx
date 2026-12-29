import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { Header } from './Header';

describe('Header', () => {
  it('opens the mobile navigation, marks the page inert and closes on Escape', async () => {
    const user = userEvent.setup();
    render(
      <>
        <Header />
        <main id="main-content">Content</main>
        <footer id="site-footer">Footer</footer>
      </>,
    );

    const toggle = screen.getByRole('button', { name: 'Open menu' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');

    await user.click(toggle);

    const menu = document.getElementById('mobile-navigation');
    expect(menu).not.toBeNull();
    expect(menu).not.toHaveAttribute('hidden');
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(document.getElementById('main-content')).toHaveAttribute('inert');
    expect(document.getElementById('site-footer')).toHaveAttribute('inert');

    await user.keyboard('{Escape}');

    expect(menu).toHaveAttribute('hidden');
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(document.getElementById('main-content')).not.toHaveAttribute(
      'inert',
    );
    expect(toggle).toHaveFocus();
  });

  it('renders the primary navigation anchors and the header CTA', () => {
    render(<Header />);

    const nav = screen.getByRole('navigation', { name: 'Main navigation' });
    expect(nav).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'Live demo' })).toHaveLength(1);
    expect(document.querySelectorAll('#mobile-navigation a').length).toBe(8);
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute(
      'href',
      '/sign-in',
    );
    expect(screen.getByRole('link', { name: 'Sign up' })).toHaveAttribute(
      'href',
      '/sign-up',
    );
  });
});
