import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeUser } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminUserDetailView } from './AdminUserDetailView';

const navigation = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: navigation.replace }),
}));

describe('AdminUserDetailView', () => {
  beforeEach(() => {
    navigation.replace.mockReset();
  });

  it('edits, blocks and deletes a user', async () => {
    let user = makeUser({ id: 'user-1', first_name: 'Mira' });
    let deleted = false;
    server.use(
      http.get('*/api/v1/users/user-1', () =>
        deleted
          ? HttpResponse.json({ detail: 'Not found' }, { status: 404 })
          : HttpResponse.json(user),
      ),
      http.patch('*/api/v1/users/user-1', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        user = { ...user, ...body } as typeof user;
        return HttpResponse.json(user);
      }),
      http.post('*/api/v1/users/user-1/block', () => {
        user = { ...user, is_blocked: true };
        return HttpResponse.json(user);
      }),
      http.post('*/api/v1/users/user-1/unblock', () => {
        user = { ...user, is_blocked: false };
        return HttpResponse.json(user);
      }),
      http.delete('*/api/v1/users/user-1', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const actor = userEvent.setup();
    renderWithProviders(<AdminUserDetailView userId="user-1" />);

    const firstName = await screen.findByLabelText(/First name/);
    expect(firstName).toHaveValue('Mira');
    await actor.clear(firstName);
    await actor.type(firstName, 'Mira Updated');
    await actor.click(screen.getByRole('button', { name: 'Save user' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'User profile saved.',
    );

    await actor.click(screen.getByRole('button', { name: 'Block user' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'User blocked.',
    );
    expect(screen.getByRole('button', { name: 'Unblock user' })).toBeVisible();
    await actor.click(screen.getByRole('button', { name: 'Unblock user' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'User unblocked.',
    );

    await actor.click(screen.getByRole('button', { name: 'Delete user' }));
    await actor.click(
      screen.getByRole('button', { name: 'Delete user permanently' }),
    );
    await waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith('/admin/users'),
    );
  });
});
