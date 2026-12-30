'use client';

import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useUnlinkProviderMutation } from '../../../_lib/api/mutations';
import { useUser } from '../../../_lib/selectors';

export function ProvidersCard() {
  const user = useUser();
  const unlinkProvider = useUnlinkProviderMutation();
  const [message, setMessage] = useState<{
    tone: 'ok' | 'error';
    text: string;
  } | null>(null);
  const [pendingId, setPendingId] = useState<'google' | 'telegram' | null>(
    null,
  );

  const providers = [
    {
      id: 'google' as const,
      label: 'Google',
      letter: 'G',
      linked: user.google_linked,
      description: user.google_linked
        ? 'Connected — use Google to sign in.'
        : 'Not linked yet.',
    },
    {
      id: 'telegram' as const,
      label: 'Telegram',
      letter: 'T',
      linked: user.telegram_linked,
      description: user.telegram_linked
        ? 'Connected — you can sign in and pay with Telegram.'
        : 'Not linked yet — optional for Google sign-in.',
    },
  ];

  const disconnect = async (id: 'google' | 'telegram') => {
    setMessage(null);
    setPendingId(id);
    try {
      await unlinkProvider.mutateAsync(id);
      setMessage({ tone: 'ok', text: 'Sign-in method unlinked.' });
    } catch (error) {
      setMessage({ tone: 'error', text: toApiErrorMessage(error) });
    } finally {
      setPendingId(null);
    }
  };

  const connect = (id: 'google' | 'telegram') => {
    setMessage(null);
    setMessage({
      tone: 'error',
      text: `Linking an additional ${id === 'google' ? 'Google' : 'Telegram'} account is not available from the dashboard yet. Sign in with that provider to use it.`,
    });
  };

  return (
    <section className="dash-card p-5 sm:p-6">
      <h2 className="text-[18px] font-extrabold text-ink">Sign-in methods</h2>
      <p className="mt-1 text-[13px] text-ink/60">
        Donaraid uses Telegram or Google — no passwords. Keep at least one
        method connected.
      </p>

      <ul className="mt-4 flex list-none flex-col gap-3">
        {providers.map((provider) => (
          <li
            key={provider.id}
            className="flex flex-wrap items-center justify-between gap-3 border-2 border-ink/15 bg-mist p-3"
          >
            <div className="flex min-w-0 items-center gap-3">
              <span className="flex h-10 w-10 flex-none items-center justify-center border-2 border-ink bg-white font-pixel text-[13px] text-ink shadow-[2px_2px_0_#0b1324]">
                {provider.letter}
              </span>
              <div className="min-w-0">
                <p className="flex flex-wrap items-center gap-2 text-[14px] font-extrabold text-ink">
                  {provider.label}
                  <span
                    className={
                      provider.linked
                        ? 'dash-badge dash-badge--success'
                        : 'dash-badge dash-badge--neutral'
                    }
                  >
                    {provider.linked ? 'Connected' : 'Not linked'}
                  </span>
                </p>
                <p className="mt-1 text-[12px] leading-relaxed text-ink/60">
                  {provider.description}
                </p>
              </div>
            </div>
            <button
              type="button"
              className={
                provider.linked
                  ? 'dash-btn dash-btn--secondary dash-btn--sm'
                  : 'dash-btn dash-btn--mint dash-btn--sm'
              }
              disabled={pendingId === provider.id}
              onClick={() =>
                provider.linked ? disconnect(provider.id) : connect(provider.id)
              }
            >
              {pendingId === provider.id
                ? 'Working…'
                : provider.linked
                  ? 'Disconnect'
                  : 'Connect'}
            </button>
          </li>
        ))}
      </ul>

      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={
            message.tone === 'error'
              ? 'mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]'
              : 'mt-3 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]'
          }
        >
          {message.text}
        </p>
      ) : null}
    </section>
  );
}
