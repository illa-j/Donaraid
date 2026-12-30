import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeCharacter, makeUser } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminResourceView } from './AdminResourceView';
import { AdminUsersView } from './AdminUsersView';

const { rowSpy } = vi.hoisted(() => ({ rowSpy: vi.fn() }));

vi.mock('./admin-rows', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./admin-rows')>();
  const { memo } = await import('react');
  const AdminUserMobileRowSpy = memo(function AdminUserMobileRowSpy(
    props: React.ComponentProps<typeof actual.AdminUserMobileRow>,
  ) {
    rowSpy('user-mobile', props.user.id);
    return <actual.AdminUserMobileRow {...props} />;
  });
  const AdminUserTableRowSpy = memo(function AdminUserTableRowSpy(
    props: React.ComponentProps<typeof actual.AdminUserTableRow>,
  ) {
    rowSpy('user-table', props.user.id);
    return <actual.AdminUserTableRow {...props} />;
  });
  const AdminResourceMobileRowSpy = memo(function AdminResourceMobileRowSpy(
    props: React.ComponentProps<typeof actual.AdminResourceMobileRow>,
  ) {
    rowSpy('resource-mobile', props.record.id);
    return <actual.AdminResourceMobileRow {...props} />;
  });
  const AdminResourceTableRowSpy = memo(function AdminResourceTableRowSpy(
    props: React.ComponentProps<typeof actual.AdminResourceTableRow>,
  ) {
    rowSpy('resource-table', props.record.id);
    return <actual.AdminResourceTableRow {...props} />;
  });
  return {
    ...actual,
    AdminUserMobileRow: AdminUserMobileRowSpy,
    AdminUserTableRow: AdminUserTableRowSpy,
    AdminResourceMobileRow: AdminResourceMobileRowSpy,
    AdminResourceTableRow: AdminResourceTableRowSpy,
  };
});

describe('admin search memo boundaries', () => {
  beforeEach(() => {
    rowSpy.mockClear();
  });

  it('keeps unchanged user rows from re-rendering while search is deferred', async () => {
    server.use(
      http.get('*/api/v1/users', () =>
        HttpResponse.json([
          makeUser({ id: 'user-1', first_name: 'Mira', username: 'mira' }),
          makeUser({ id: 'user-2', first_name: 'Alex', username: 'alex' }),
        ]),
      ),
      http.get('*/api/v1/users/count', () => HttpResponse.json(2)),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminUsersView />);

    expect(await screen.findAllByText(/Mira/)).not.toHaveLength(0);
    expect(screen.getAllByText(/Alex/).length).toBeGreaterThan(0);
    rowSpy.mockClear();

    await user.type(screen.getByLabelText('Search users'), 'alex');
    await waitFor(() => expect(screen.queryByText(/Mira/)).toBeNull());
    expect(screen.getAllByText(/Alex/).length).toBeGreaterThan(0);
    expect(rowSpy.mock.calls.some(([, id]) => id === 'user-2')).toBe(false);
  });

  it('keeps unchanged resource rows from re-rendering while search is deferred', async () => {
    server.use(
      http.get('*/api/v1/characters', () =>
        HttpResponse.json([
          makeCharacter({ id: 'char-1', name: 'Bolt' }),
          makeCharacter({ id: 'char-2', name: 'Pixel' }),
        ]),
      ),
      http.get('*/api/v1/characters/count', () => HttpResponse.json(2)),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminResourceView resource="characters" />);

    expect(await screen.findAllByText('Bolt')).not.toHaveLength(0);
    expect(screen.getAllByText('Pixel').length).toBeGreaterThan(0);
    rowSpy.mockClear();

    await user.type(screen.getByLabelText(/Search characters/), 'pixel');
    await waitFor(() => expect(screen.queryByText('Bolt')).toBeNull());
    expect(screen.getAllByText('Pixel').length).toBeGreaterThan(0);
    expect(rowSpy.mock.calls.some(([, id]) => id === 'char-2')).toBe(false);
  });
});
