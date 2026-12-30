import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminLoginForm } from './AdminLoginForm';

const navigation = vi.hoisted(() => ({ replace: vi.fn(), push: vi.fn() }));

vi.mock('next/navigation', () => ({
  useRouter: () => ({
    replace: navigation.replace,
    push: navigation.push,
    prefetch: vi.fn(),
    refresh: vi.fn(),
  }),
}));

describe('AdminLoginForm', () => {
  beforeEach(() => {
    navigation.replace.mockReset();
  });

  it('signs in and navigates to /admin', async () => {
    const posted: unknown[] = [];
    server.use(
      http.post('*/api/v1/admins/login', async ({ request }) => {
        posted.push(await request.json());
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminLoginForm />);
    await user.type(screen.getByLabelText('Username'), 'root');
    await user.type(screen.getByLabelText('Password'), 'StrongPass1');
    await user.click(screen.getByRole('button', { name: 'Sign in to admin' }));
    await vi.waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith('/admin'),
    );
    expect(posted[0]).toEqual({ username: 'root', password: 'StrongPass1' });
  });

  it('validates fields and shows invalid credentials without refreshing', async () => {
    let refreshCalled = false;
    server.use(
      http.post('*/api/v1/admins/login', () =>
        HttpResponse.json({ detail: 'Invalid credentials' }, { status: 401 }),
      ),
      http.post('*/api/v1/admins/refresh', () => {
        refreshCalled = true;
        return new HttpResponse(null, { status: 401 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminLoginForm />);
    await user.click(screen.getByRole('button', { name: 'Sign in to admin' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Username must be at least 2 characters.',
    );
    await user.type(screen.getByLabelText('Username'), 'root');
    await user.type(screen.getByLabelText('Password'), 'wrong');
    await user.click(screen.getByRole('button', { name: 'Sign in to admin' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Invalid credentials',
    );
    expect(refreshCalled).toBe(false);
    expect(navigation.replace).not.toHaveBeenCalled();
  });
});
