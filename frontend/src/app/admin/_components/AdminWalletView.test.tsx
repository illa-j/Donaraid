import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import {
  makePayment,
  makeTransaction,
  makeWallet,
} from '@/shared/test/factories';
import { AdminWalletView } from './AdminWalletView';

const owner = {
  id: 'admin-1',
  username: 'root',
  is_owner: true,
  created_at: null,
  updated_at: null,
};

describe('AdminWalletView', () => {
  it('allows an owner to adjust a wallet and validates input', async () => {
    const posted: unknown[] = [];
    server.use(
      http.get('*/api/v1/admins/me', () => HttpResponse.json(owner)),
      http.get('*/api/v1/wallets', () =>
        HttpResponse.json([makeWallet({ user_id: 'user-1', balance: 100 })]),
      ),
      http.get('*/api/v1/payments', () => HttpResponse.json([makePayment()])),
      http.get('*/api/v1/transactions', () =>
        HttpResponse.json([makeTransaction()]),
      ),
      http.post('*/api/v1/wallets/user-1/adjustments', async ({ request }) => {
        posted.push(await request.json());
        return HttpResponse.json(
          makeWallet({ user_id: 'user-1', balance: 150 }),
        );
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminWalletView />);
    expect(await screen.findByText(/100 credits/)).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Payments' })).toBeInTheDocument();
    expect(
      screen.getByRole('table', { name: 'Transactions' }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Apply adjustment' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Choose a wallet first.',
    );
    await user.selectOptions(screen.getByLabelText(/Wallet \/ user/), 'user-1');
    await user.type(screen.getByLabelText(/^Amount/), '50');
    await user.type(screen.getByLabelText(/^Reason/), 'Goodwill credit');
    await user.click(screen.getByRole('button', { name: 'Apply adjustment' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'New balance: 150 credits.',
    );
    expect(posted[0]).toEqual({
      amount: 50,
      reason: 'Goodwill credit',
    });
  });
});
