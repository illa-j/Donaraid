import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminSettingsView } from './AdminSettingsView';

const navigation = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: navigation.replace }),
}));

const owner = {
  id: 'admin-1',
  username: 'root',
  is_owner: true,
  created_at: null,
  updated_at: null,
};

describe('AdminSettingsView', () => {
  beforeEach(() => {
    navigation.replace.mockReset();
  });

  it('validates and changes the password, then redirects to login', async () => {
    const posted: unknown[] = [];
    server.use(
      http.get('*/api/v1/admins/me', () => HttpResponse.json(owner)),
      http.post('*/api/v1/admins/change-password', async ({ request }) => {
        posted.push(await request.json());
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminSettingsView />);
    expect(await screen.findByText('root')).toBeInTheDocument();
    await user.type(screen.getByLabelText(/Current password/), 'OldPass123');
    await user.type(screen.getByLabelText(/^New password/), 'NewPass123');
    await user.type(
      screen.getByLabelText(/Confirm new password/),
      'Different123',
    );
    await user.click(screen.getByRole('button', { name: 'Change password' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Passwords do not match.',
    );
    await user.clear(screen.getByLabelText(/Confirm new password/));
    await user.type(
      screen.getByLabelText(/Confirm new password/),
      'NewPass123',
    );
    await user.click(screen.getByRole('button', { name: 'Change password' }));
    await vi.waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith('/admin/login'),
    );
    expect(posted[0]).toEqual({
      current_password: 'OldPass123',
      new_password: 'NewPass123',
    });
  });
});
