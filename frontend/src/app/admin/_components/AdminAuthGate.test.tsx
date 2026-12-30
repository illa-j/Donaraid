import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminAuthGate } from './AdminAuthGate';

const navigation = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock('next/navigation', () => ({
  useRouter: () => ({ replace: navigation.replace }),
}));

const admin = {
  id: 'admin-1',
  username: 'root',
  is_owner: true,
  created_at: null,
  updated_at: null,
};

describe('AdminAuthGate', () => {
  beforeEach(() => {
    navigation.replace.mockReset();
  });

  it('renders children for a valid admin session', async () => {
    server.use(http.get('*/api/v1/admins/me', () => HttpResponse.json(admin)));
    renderWithProviders(
      <AdminAuthGate>
        <p>Admin ready</p>
      </AdminAuthGate>,
    );
    expect(await screen.findByText('Admin ready')).toBeInTheDocument();
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it('redirects anonymous admins to the admin login', async () => {
    server.use(
      http.get('*/api/v1/admins/me', () =>
        HttpResponse.json(
          { detail: 'Authentication required' },
          { status: 401 },
        ),
      ),
      http.post(
        '*/api/v1/admins/refresh',
        () => new HttpResponse(null, { status: 401 }),
      ),
    );
    renderWithProviders(
      <AdminAuthGate>
        <p>Should not render</p>
      </AdminAuthGate>,
    );
    await vi.waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith('/admin/login'),
    );
    expect(screen.queryByText('Should not render')).toBeNull();
  });

  it('shows a retry state for API errors', async () => {
    server.use(http.get('*/api/v1/admins/me', () => HttpResponse.error()));
    renderWithProviders(
      <AdminAuthGate>
        <p>Hidden</p>
      </AdminAuthGate>,
    );
    expect(
      await screen.findByText('Could not load admin session'),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeVisible();
  });
});
