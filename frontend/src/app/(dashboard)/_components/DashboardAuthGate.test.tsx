import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { DashboardAuthGate } from './DashboardAuthGate';

const navigation = vi.hoisted(() => ({
  replace: vi.fn(),
  push: vi.fn(),
  prefetch: vi.fn(),
  refresh: vi.fn(),
  pathname: '/dashboard/characters',
}));

vi.mock('next/navigation', () => ({
  useRouter: () => ({
    replace: navigation.replace,
    push: navigation.push,
    prefetch: navigation.prefetch,
    refresh: navigation.refresh,
  }),
  usePathname: () => navigation.pathname,
}));

describe('DashboardAuthGate', () => {
  beforeEach(() => {
    navigation.replace.mockReset();
    navigation.pathname = '/dashboard/characters';
  });

  it('waits for the session and bootstrap queries, then renders children', async () => {
    renderWithProviders(
      <DashboardAuthGate>
        <div>Workspace ready</div>
      </DashboardAuthGate>,
    );

    expect(screen.getByText('Checking your session…')).toBeInTheDocument();
    expect(await screen.findByText('Workspace ready')).toBeInTheDocument();
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it('redirects unauthenticated users to sign-in with a next path', async () => {
    server.use(
      http.get('*/api/v1/users/me', () =>
        HttpResponse.json(
          { detail: 'Authentication required' },
          { status: 401 },
        ),
      ),
      http.post(
        '*/api/v1/users/auth/refresh',
        () => new HttpResponse(null, { status: 401 }),
      ),
    );

    renderWithProviders(
      <DashboardAuthGate>
        <div>Should not render</div>
      </DashboardAuthGate>,
    );

    await vi.waitFor(() => {
      expect(navigation.replace).toHaveBeenCalledWith(
        `/sign-in?next=${encodeURIComponent('/dashboard/characters')}`,
      );
    });
  });

  it('shows a retry state for non-auth API errors', async () => {
    server.use(http.get('*/api/v1/users/me', () => HttpResponse.error()));

    renderWithProviders(
      <DashboardAuthGate>
        <div>Should not render</div>
      </DashboardAuthGate>,
    );

    expect(
      await screen.findByText('Could not load your account'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Try again' }),
    ).toBeInTheDocument();
  });
});
