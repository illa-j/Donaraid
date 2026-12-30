import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useEffect } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { AdminShell } from './AdminShell';

vi.mock('next/navigation', () => ({
  usePathname: () => '/admin',
  useRouter: () => ({ replace: vi.fn() }),
}));

vi.mock('@/shared/components/layout/Logo', () => ({
  Logo: () => <span>Logo</span>,
}));

vi.mock('../_lib/api/queries', () => ({
  useAdminMe: () => ({
    data: { id: 'admin-1', username: 'root', is_owner: true },
  }),
}));

vi.mock('../_lib/api/mutations', () => ({
  useAdminLogoutMutation: () => ({
    isPending: false,
    mutateAsync: vi.fn(),
  }),
}));

describe('AdminShell', () => {
  it('does not re-render admin page content when the mobile drawer opens', async () => {
    let childRenders = 0;
    function ChildProbe() {
      useEffect(() => {
        childRenders += 1;
      });
      return <p>Admin content</p>;
    }
    const user = userEvent.setup();
    render(
      <AdminShell>
        <ChildProbe />
      </AdminShell>,
    );
    expect(screen.getByText('Admin content')).toBeInTheDocument();
    expect(childRenders).toBe(1);

    await user.click(
      screen.getByRole('button', { name: 'Open admin navigation menu' }),
    );
    expect(
      screen.getByRole('dialog', { name: 'Admin navigation' }),
    ).toBeInTheDocument();
    expect(childRenders).toBe(1);
  });
});
