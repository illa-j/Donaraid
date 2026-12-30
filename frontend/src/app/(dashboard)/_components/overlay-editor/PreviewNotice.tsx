'use client';

import { cx } from '@/shared/lib/cx';
import { messageClass, type Message } from './editor-utils';

export function PreviewNotice({ notice }: { readonly notice: Message | null }) {
  if (!notice) return null;
  return (
    <p
      role={notice.tone === 'error' ? 'alert' : 'status'}
      className={cx('mt-3', messageClass(notice.tone))}
    >
      {notice.text}
    </p>
  );
}
