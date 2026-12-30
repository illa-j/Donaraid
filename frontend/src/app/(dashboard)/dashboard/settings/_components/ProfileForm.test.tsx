import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { makeUser } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { createTestQueryClient } from '@/shared/test/query-client';
import { queryKeys } from '../../../_lib/api/queries';
import { ProfileForm } from './ProfileForm';

describe('ProfileForm', () => {
  it('validates and saves the profile through the API', async () => {
    let submitted: Record<string, unknown> | null = null;
    server.use(
      http.patch('*/api/v1/users/me', async ({ request }) => {
        submitted = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ ...makeUser(), ...submitted });
      }),
    );
    const queryClient = createTestQueryClient();
    queryClient.setQueryData(queryKeys.me, makeUser());

    const user = userEvent.setup();
    renderWithProviders(<ProfileForm />, { queryClient });

    const firstName = screen.getByLabelText(/First name/);
    expect(firstName).toHaveValue('Dev');

    await user.clear(firstName);
    await user.click(screen.getByRole('button', { name: 'Save profile' }));
    expect(screen.getByRole('alert')).toHaveTextContent(
      'First name is required',
    );
    expect(submitted).toBeNull();

    await user.type(firstName, 'Nova');
    await user.clear(screen.getByLabelText('Username'));
    await user.type(screen.getByLabelText('Username'), 'nova_creator');
    await user.selectOptions(screen.getByLabelText('Language'), 'uk');
    await user.click(screen.getByRole('button', { name: 'Save profile' }));

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Profile saved.',
    );
    expect(submitted).toMatchObject({
      first_name: 'Nova',
      username: 'nova_creator',
      language_code: 'uk',
    });
  });

  it('shows an API error without losing the entered value', async () => {
    server.use(
      http.patch('*/api/v1/users/me', () =>
        HttpResponse.json({ detail: 'Username is taken' }, { status: 409 }),
      ),
    );
    const queryClient = createTestQueryClient();
    queryClient.setQueryData(queryKeys.me, makeUser());

    const user = userEvent.setup();
    renderWithProviders(<ProfileForm />, { queryClient });
    const firstName = screen.getByLabelText(/First name/);
    await user.clear(firstName);
    await user.type(firstName, 'Taken');
    await user.click(screen.getByRole('button', { name: 'Save profile' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Username is taken',
    );
    expect(firstName).toHaveValue('Taken');
  });
});
