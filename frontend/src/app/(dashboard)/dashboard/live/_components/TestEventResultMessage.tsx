'use client';

import { statusToneClass, type StatusTone } from './helpers';

export function TestEventResultMessage({
  message,
}: {
  readonly message: { readonly tone: StatusTone; readonly text: string } | null;
}) {
  if (!message) return null;
  return (
    <p
      role={message.tone === 'error' ? 'alert' : 'status'}
      className={`mt-4 ${statusToneClass(message.tone)}`}
    >
      {message.text}
    </p>
  );
}
