import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminAdminsView } from './AdminAdminsView';

const owner = {
  id: 'admin-1',
  username: 'root',
  is_owner: true,
  created_at: null,
  updated_at: null,
};

describe('AdminAdminsView', () => {
  it('lets an owner create and delete another admin', async () => {
    let admins = [owner];
    server.use(
      http.get('*/api/v1/admins/me', () => HttpResponse.json(owner)),
      http.get('*/api/v1/admins/count', () => HttpResponse.json(admins.length)),
      http.get('*/api/v1/admins', () => HttpResponse.json(admins)),
      http.post('*/api/v1/admins', async ({ request }) => {
        const body = (await request.json()) as {
          username: string;
          is_owner: boolean;
        };
        const created = {
          id: 'admin-2',
          username: body.username,
          is_owner: body.is_owner,
          created_at: null,
          updated_at: null,
        };
        admins = [...admins, created];
        return HttpResponse.json(created, { status: 201 });
      }),
      http.delete('*/api/v1/admins/admin-2', () => {
        admins = admins.filter((admin) => admin.id !== 'admin-2');
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminAdminsView />);

    expect(await screen.findByText('root')).toBeInTheDocument();
    await user.type(screen.getByLabelText(/Username/), 'moderator');
    await user.type(screen.getByLabelText(/^Password/), 'StrongPass2');
    await user.click(screen.getByRole('button', { name: 'Create admin' }));
    expect(await screen.findByText('moderator')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(
      'Admin “moderator” created.',
    );

    const modCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('moderator'))!;
    const deleteButton = await import('@testing-library/react').then((rtl) =>
      rtl.within(modCard).getByRole('button', { name: 'Delete' }),
    );
    await user.click(deleteButton);
    await user.click(screen.getByRole('button', { name: 'Delete admin' }));
    await waitFor(() => expect(screen.queryByText('moderator')).toBeNull());
  });

  it('shows an owner-only notice for moderators', async () => {
    server.use(
      http.get('*/api/v1/admins/me', () =>
        HttpResponse.json({ ...owner, is_owner: false }),
      ),
    );
    renderWithProviders(<AdminAdminsView />);
    expect(
      await screen.findByText('Owner access is required to manage admins.'),
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Create admin' })).toBeNull();
  });
});
