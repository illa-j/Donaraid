'use client';

import { useState } from 'react';
import { DashIcon } from '../../../_components/DashIcon';

export function IngestTokenNotice({
  overlayId,
  token,
  onDismiss,
}: {
  readonly overlayId: string;
  readonly token: string;
  readonly onDismiss: () => void;
}) {
  const [message, setMessage] = useState<{
    tone: 'ok' | 'error';
    text: string;
  } | null>(null);

  const copy = async () => {
    setMessage(null);
    try {
      await navigator.clipboard.writeText(token);
      setMessage({ tone: 'ok', text: 'Ingest token copied.' });
    } catch {
      setMessage({
        tone: 'error',
        text: 'Could not access the clipboard — select and copy the token manually.',
      });
    }
  };

  return (
    <section
      aria-label="New ingest token"
      className="mb-5 border-2 border-[#b45309] bg-[#fffbeb] p-4"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.1em] text-[#92400e] uppercase">
            Shown once · overlay {overlayId}
          </p>
          <h2 className="mt-2 text-[16px] font-extrabold text-ink">
            Ingest token
          </h2>
        </div>
        <button
          type="button"
          className="dash-btn dash-btn--secondary dash-btn--sm"
          onClick={onDismiss}
        >
          Dismiss
        </button>
      </div>
      <div className="mt-3 flex min-w-0 flex-col gap-2 sm:flex-row sm:items-start">
        <code
          tabIndex={0}
          className="min-w-0 flex-1 overflow-x-auto border-2 border-ink/20 bg-white px-3 py-2 font-mono text-[12px] leading-relaxed break-all text-ink select-all"
        >
          {token}
        </code>
        <button
          type="button"
          className="dash-btn dash-btn--primary dash-btn--sm flex-none"
          onClick={() => void copy()}
        >
          <DashIcon name="external" size={14} />
          Copy token
        </button>
      </div>
      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={
            message.tone === 'error'
              ? 'mt-2 text-[13px] font-semibold text-[#a3123d]'
              : 'mt-2 text-[13px] font-semibold text-[#065f46]'
          }
        >
          {message.text}
        </p>
      ) : null}
      <p className="mt-2 text-[12px] leading-relaxed font-semibold text-[#92400e]">
        Copy this token now. For security it is never shown again after you
        leave or refresh this page; rotate it to get a new one.
      </p>
      <p className="mt-1 text-[12px] leading-relaxed text-ink/65">
        Send events to{' '}
        <code className="font-mono">POST /api/v1/live/ingest</code> with the
        header <code className="font-mono">X-Ingest-Token: &lt;token&gt;</code>.
      </p>
    </section>
  );
}
