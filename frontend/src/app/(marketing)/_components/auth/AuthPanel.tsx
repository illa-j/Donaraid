'use client';

import Link from 'next/link';
import { useState, type ReactNode } from 'react';

type AuthMode = 'sign-in' | 'sign-up';

interface AuthPanelProps {
  readonly mode: AuthMode;
}

const GOOGLE_AUTH_URL = (process.env.NEXT_PUBLIC_AUTH_GOOGLE_URL ?? '').trim();
const TELEGRAM_AUTH_URL = (
  process.env.NEXT_PUBLIC_AUTH_TELEGRAM_URL ?? ''
).trim();

function GoogleIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <path
        fill="#4285F4"
        d="M21.35 12.2c0-.7-.06-1.36-.18-2H12v3.8h5.25a4.5 4.5 0 0 1-1.95 2.95v2.45h3.15c1.85-1.7 2.9-4.2 2.9-7.2z"
      />
      <path
        fill="#34A853"
        d="M12 21.5c2.64 0 4.86-.87 6.48-2.36l-3.15-2.45c-.88.59-2 .94-3.33.94-2.56 0-4.73-1.73-5.5-4.06H3.3v2.53A9.74 9.74 0 0 0 12 21.5z"
      />
      <path
        fill="#FBBC05"
        d="M6.5 13.57a5.86 5.86 0 0 1 0-3.14V7.9H3.3a9.75 9.75 0 0 0 0 8.7l3.2-2.53z"
      />
      <path
        fill="#EA4335"
        d="M12 6.37c1.43 0 2.72.49 3.73 1.45l2.8-2.8C16.86 3.5 14.64 2.5 12 2.5a9.74 9.74 0 0 0-8.7 5.4l3.2 2.53c.77-2.33 2.94-4.06 5.5-4.06z"
      />
    </svg>
  );
}

function TelegramIcon() {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <circle cx="12" cy="12" r="11" fill="#229ED9" />
      <path
        fill="#ffffff"
        d="M18.2 7.3 5.8 12.1c-.8.3-.8 1.4.1 1.6l3.1.9 1.2 3.5c.2.6 1 .8 1.5.3l1.7-1.9 3.2 2.4c.6.4 1.4.1 1.6-.6l2.1-9.8c.2-1-.6-1.6-1.5-1.2z"
      />
    </svg>
  );
}

interface ProviderConfig {
  readonly id: 'google' | 'telegram';
  readonly name: string;
  readonly label: string;
  readonly href: string;
  readonly icon: ReactNode;
}

const PROVIDERS: readonly ProviderConfig[] = [
  {
    id: 'google',
    name: 'Google',
    label: 'Continue with Google',
    href: GOOGLE_AUTH_URL,
    icon: <GoogleIcon />,
  },
  {
    id: 'telegram',
    name: 'Telegram',
    label: 'Continue with Telegram',
    href: TELEGRAM_AUTH_URL,
    icon: <TelegramIcon />,
  },
];

/**
 * Social-only auth actions. When the backend OAuth start URLs are provided via
 * NEXT_PUBLIC_AUTH_GOOGLE_URL / NEXT_PUBLIC_AUTH_TELEGRAM_URL they act as plain
 * redirects; before that, clicking explains that the auth service is not wired
 * yet instead of navigating to a broken page.
 */
export function AuthPanel({ mode }: AuthPanelProps) {
  const [notice, setNotice] = useState<string | null>(null);
  const isSignUp = mode === 'sign-up';

  return (
    <div>
      <div className="flex flex-col gap-3">
        {PROVIDERS.map((provider) =>
          provider.href ? (
            <a
              key={provider.id}
              href={provider.href}
              className="auth-provider"
              data-provider={provider.id}
            >
              <span className="auth-provider__icon">{provider.icon}</span>
              <span className="auth-provider__label">{provider.label}</span>
            </a>
          ) : (
            <button
              key={provider.id}
              type="button"
              className="auth-provider"
              data-provider={provider.id}
              onClick={() =>
                setNotice(
                  `${provider.name} sign-in is not connected yet — the auth service is coming soon.`,
                )
              }
            >
              <span className="auth-provider__icon">{provider.icon}</span>
              <span className="auth-provider__label">{provider.label}</span>
            </button>
          ),
        )}
      </div>

      <p
        className="mt-4 min-h-[22px] text-[13px] leading-snug font-semibold text-ink/65"
        role="status"
        aria-live="polite"
      >
        {notice ?? 'No passwords. No email codes. Just Telegram or Google.'}
      </p>

      <p className="mt-5 text-[12.5px] leading-relaxed text-ink/60">
        By {isSignUp ? 'creating an account' : 'signing in'}, you agree to our{' '}
        <Link
          href="/terms"
          className="font-bold text-ink underline decoration-ink/30 underline-offset-2 hover:text-[#1d4ed8]"
        >
          Terms of Service
        </Link>{' '}
        and acknowledge our{' '}
        <Link
          href="/privacy"
          className="font-bold text-ink underline decoration-ink/30 underline-offset-2 hover:text-[#1d4ed8]"
        >
          Privacy Policy
        </Link>
        .
      </p>

      <p className="mt-7 border-t-2 border-dashed border-ink/10 pt-5 text-[14px] font-semibold text-ink/70">
        {isSignUp ? 'Already have an account? ' : 'New to Donaraid? '}
        <Link
          href={isSignUp ? '/sign-in' : '/sign-up'}
          className="font-extrabold text-ink underline decoration-2 underline-offset-4 transition-colors hover:text-[#1d4ed8]"
        >
          {isSignUp ? 'Sign in' : 'Create an account'}
        </Link>
      </p>
    </div>
  );
}
