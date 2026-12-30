import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { makeUser } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminUsersView } from './AdminUsersView';

describe('AdminUsersView', () => {
  it('lists users, filters by search and links to the user detail', async () => {
    server.use(
      http.get('*/api/v1/users', () =>
        HttpResponse.json([
          makeUser({ id: 'user-1', first_name: 'Mira', username: 'mira' }),
          makeUser({
            id: 'user-2',
            first_name: 'Alex',
            username: 'alex',
            is_blocked: true,
          }),
        ]),
      ),
      http.get('*/api/v1/users/count', () => HttpResponse.json(2)),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminUsersView />);
    expect(await screen.findByText(/2 total/)).toBeInTheDocument();
    expect(
      screen.getAllByRole('link', { name: 'View user' }).length,
    ).toBeGreaterThan(0);
    expect(screen.getAllByText('Blocked').length).toBeGreaterThan(0);

    await user.type(screen.getByLabelText('Search users'), 'alex');
    expect(screen.queryByText('Mira')).toBeNull();
    const links = screen
      .getAllByRole('link')
      .map((link) => link.getAttribute('href'));
    expect(links).toContain('/admin/users/user-2');
    expect(links).not.toContain('/admin/users/user-1');
    await user.clear(screen.getByLabelText('Search users'));
    await user.type(screen.getByLabelText('Search users'), 'nobody');
    expect(await screen.findByText('No users match')).toBeInTheDocument();
  });
});
