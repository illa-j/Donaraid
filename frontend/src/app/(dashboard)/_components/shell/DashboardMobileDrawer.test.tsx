import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DashboardMobileDrawer } from './DashboardMobileDrawer';

vi.mock('@/shared/components/layout/Logo', () => ({
  Logo: () => <span>Logo</span>,
}));

vi.mock('./SidebarNavigation', () => ({
  SidebarNavigation: () => (
    <nav aria-label="Dashboard navigation">
      <a href="/dashboard/triggers">Triggers</a>
      <a href="/dashboard/live">Live studio</a>
    </nav>
  ),
}));

vi.mock('./SidebarProfile', () => ({
  SidebarProfile: () => (
    <button type="button" onClick={() => undefined}>
      Sign out
    </button>
  ),
}));

describe('DashboardMobileDrawer', () => {
  it('is a modal dialog that traps Tab focus and closes on backdrop/button', async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<DashboardMobileDrawer onClose={onClose} />);

    const dialog = screen.getByRole('dialog', {
      name: 'Dashboard navigation',
    });
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog).toHaveAttribute('id', 'dashboard-mobile-nav');

    await user.click(
      screen.getAllByRole('button', { name: 'Close navigation menu' }).at(-1)!,
    );
    expect(onClose).toHaveBeenCalledTimes(1);
    await user.click(
      screen.getAllByRole('button', { name: 'Close navigation menu' })[0]!,
    );
    expect(onClose).toHaveBeenCalledTimes(2);

    const closeButton = screen
      .getAllByRole('button', { name: 'Close navigation menu' })
      .at(-1)!;
    const signOut = screen.getByRole('button', { name: 'Sign out' });
    const logoLink = screen.getByRole('link', { name: 'Donaraid dashboard' });
    expect(closeButton).toBeVisible();
    logoLink.focus();
    expect(logoLink).toHaveFocus();
    await user.tab({ shift: true });
    expect(signOut).toHaveFocus();
    await user.tab();
    expect(logoLink).toHaveFocus();
  });
});
