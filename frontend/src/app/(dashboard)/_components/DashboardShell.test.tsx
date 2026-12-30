import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useEffect } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { DashboardShell } from './DashboardShell';

vi.mock('@/shared/components/layout/Logo', () => ({
  Logo: () => <span>Logo</span>,
}));

vi.mock('./shell/SidebarNavigation', () => ({
  SidebarNavigation: () => <nav>Sidebar navigation</nav>,
}));

vi.mock('./shell/SidebarProfile', () => ({
  SidebarProfile: () => <div>Sidebar profile</div>,
}));

vi.mock('./shell/DashboardMobileDrawer', () => ({
  DashboardMobileDrawer: ({ onClose }: { readonly onClose: () => void }) => (
    <button type="button" onClick={onClose}>
      Close mobile drawer
    </button>
  ),
}));

vi.mock('./shell/DashboardTopbar', () => ({
  DashboardTopbar: ({
    mobileOpen,
    onOpenMenu,
    menuButtonRef,
  }: {
    readonly mobileOpen: boolean;
    readonly onOpenMenu: () => void;
    readonly menuButtonRef?: React.RefObject<HTMLButtonElement | null>;
  }) => (
    <button
      ref={menuButtonRef}
      type="button"
      aria-expanded={mobileOpen}
      onClick={onOpenMenu}
    >
      Open mobile menu
    </button>
  ),
}));

describe('DashboardShell', () => {
  it('opens and closes the mobile drawer with Escape and restores body scroll', async () => {
    const user = userEvent.setup();
    render(
      <DashboardShell>
        <p>Dashboard content</p>
      </DashboardShell>,
    );

    expect(screen.getByText('Dashboard content')).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Close mobile drawer' }),
    ).toBeNull();
    expect(document.body.style.overflow).toBe('');

    await user.click(screen.getByRole('button', { name: 'Open mobile menu' }));
    expect(
      screen.getByRole('button', { name: 'Close mobile drawer' }),
    ).toBeVisible();
    expect(document.body.style.overflow).toBe('hidden');

    await user.keyboard('{Escape}');
    expect(
      screen.queryByRole('button', { name: 'Close mobile drawer' }),
    ).toBeNull();
    expect(document.body.style.overflow).toBe('');
    expect(
      screen.getByRole('button', { name: 'Open mobile menu' }),
    ).toHaveFocus();

    await user.click(screen.getByRole('button', { name: 'Open mobile menu' }));
    await user.click(
      screen.getByRole('button', { name: 'Close mobile drawer' }),
    );
    expect(document.body.style.overflow).toBe('');
  });

  it('cleans up body overflow and key listener when unmounted while open', async () => {
    const user = userEvent.setup();
    const removeListener = vi.spyOn(document, 'removeEventListener');
    const { unmount } = render(
      <DashboardShell>
        <p>Dashboard content</p>
      </DashboardShell>,
    );

    await user.click(screen.getByRole('button', { name: 'Open mobile menu' }));
    expect(document.body.style.overflow).toBe('hidden');

    unmount();
    expect(document.body.style.overflow).toBe('');
    expect(removeListener).toHaveBeenCalledWith(
      'keydown',
      expect.any(Function),
    );
    removeListener.mockRestore();
  });

  it('does not re-render page content when the mobile drawer opens', async () => {
    let childRenders = 0;
    function ChildProbe() {
      useEffect(() => {
        childRenders += 1;
      });
      return <p>Dashboard content</p>;
    }
    const user = userEvent.setup();
    render(
      <DashboardShell>
        <ChildProbe />
      </DashboardShell>,
    );
    expect(childRenders).toBe(1);
    await user.click(screen.getByRole('button', { name: 'Open mobile menu' }));
    expect(
      screen.getByRole('button', { name: 'Close mobile drawer' }),
    ).toBeVisible();
    expect(childRenders).toBe(1);
  });
});
