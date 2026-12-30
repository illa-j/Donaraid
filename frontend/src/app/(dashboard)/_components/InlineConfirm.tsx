'use client';

import { useState } from 'react';
import { cx } from '@/shared/lib/cx';

interface InlineConfirmProps {
  readonly label: string;
  readonly confirmLabel?: string;
  readonly onConfirm: () => void;
  readonly className?: string;
  readonly disabled?: boolean;
}

/** Two-step inline delete/cancel confirmation without a blocking browser dialog. */
export function InlineConfirm({
  label,
  confirmLabel = 'Confirm',
  onConfirm,
  className,
  disabled = false,
}: InlineConfirmProps) {
  const [open, setOpen] = useState(false);

  if (!open) {
    return (
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen(true)}
        className={cx('dash-btn dash-btn--danger dash-btn--sm', className)}
      >
        {label}
      </button>
    );
  }

  return (
    <span
      className="inline-flex flex-wrap items-center gap-1.5"
      role="group"
      aria-label={`Confirm: ${label}`}
    >
      <button
        type="button"
        autoFocus
        onClick={() => {
          setOpen(false);
          onConfirm();
        }}
        className="dash-btn dash-btn--danger dash-btn--sm"
      >
        {confirmLabel}
      </button>
      <button
        type="button"
        onClick={() => setOpen(false)}
        className="dash-btn dash-btn--secondary dash-btn--sm"
      >
        Cancel
      </button>
    </span>
  );
}
