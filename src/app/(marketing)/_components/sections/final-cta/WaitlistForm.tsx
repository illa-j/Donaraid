'use client';

import { useRef, useState, type FormEvent } from 'react';
import { cx } from '@/shared/lib/cx';
import { PixelIcon } from '../../ui/PixelIcon';

type WaitlistStatus = 'idle' | 'error' | 'done';

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const WAITLIST_STORAGE_KEY = 'donaraid_waitlist';

interface WaitlistEntry {
  readonly email: string;
  readonly at: string;
}

function persistWaitlistEntry(email: string): void {
  // Landing-only stage: store the signup locally so nothing is lost while the
  // real endpoint is not wired yet. Swap this for a POST to your API.
  try {
    const raw = window.localStorage.getItem(WAITLIST_STORAGE_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    const entries: WaitlistEntry[] = Array.isArray(parsed) ? parsed : [];
    entries.push({ email, at: new Date().toISOString() });
    window.localStorage.setItem(WAITLIST_STORAGE_KEY, JSON.stringify(entries));
  } catch {
    // Storage may be blocked (private mode); still show the confirmation.
  }
}

/** Early-access waitlist form with client-side validation + success state. */
export function WaitlistForm() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<WaitlistStatus>('idle');
  const inputRef = useRef<HTMLInputElement | null>(null);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const value = email.trim();
    if (!EMAIL_PATTERN.test(value)) {
      setStatus('error');
      inputRef.current?.focus();
      return;
    }

    persistWaitlistEntry(value);
    setStatus('done');
  };

  return (
    <>
      {status === 'done' ? (
        <div
          className="flex flex-col items-center gap-3 border-2 border-mint bg-[#0f1b33] p-6 shadow-[6px_6px_0_0_#3ef2c8]"
          role="status"
        >
          <span className="flex h-10 w-10 items-center justify-center border-2 border-mint bg-mint">
            <PixelIcon
              name="check"
              size={20}
              palette={{ k: '#0b1324', m: '#0b1324' }}
            />
          </span>
          <p className="font-pixel text-[12px] leading-[1.6] text-white">
            YOU&apos;RE ON THE LIST!
          </p>
          <p className="text-[14px] leading-relaxed text-white/65">
            We&apos;ll email{' '}
            <span className="font-bold break-all text-mint">
              {email.trim()}
            </span>{' '}
            when Donaraid opens its doors. Keep an eye on your inbox.
          </p>
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          noValidate
          className="flex flex-col gap-3 sm:flex-row"
        >
          <label htmlFor="waitlist-email" className="sr-only">
            Email address
          </label>
          <input
            ref={inputRef}
            id="waitlist-email"
            name="email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder="you@channel.com"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              if (status === 'error') setStatus('idle');
            }}
            aria-invalid={status === 'error'}
            aria-describedby="waitlist-hint"
            className={cx(
              'h-[52px] min-w-0 flex-1 border-2 bg-white px-4 text-[15px] font-semibold text-ink placeholder:text-ink/65',
              status === 'error'
                ? 'border-[#ff5c8a]'
                : 'border-ink shadow-[3px_3px_0_0_rgba(62,242,200,0.55)]',
            )}
          />
          <button type="submit" className="btn btn-primary h-[52px]">
            Get early access
          </button>
        </form>
      )}

      <p
        id="waitlist-hint"
        className={cx(
          'mt-3.5 text-[13px] leading-snug font-semibold',
          status === 'error' ? 'text-[#ff8fab]' : 'text-white/50',
        )}
        role={status === 'error' ? 'alert' : undefined}
      >
        {status === 'error'
          ? "Hmm, that email doesn't look right. Try again?"
          : status === 'done'
            ? "One email at launch. That's the whole deal."
            : "No spam. One launch email — that's it."}
      </p>
    </>
  );
}
