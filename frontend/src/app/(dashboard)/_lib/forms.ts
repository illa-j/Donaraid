import type { FieldErrors, FieldValues } from 'react-hook-form';

/** Returns the first validation or server error message for form summaries. */
export function firstFormError<T extends FieldValues>(
  errors: FieldErrors<T>,
  serverError?: string | null,
): string | null {
  for (const error of Object.values(errors)) {
    if (!error || typeof error !== 'object') continue;
    const message = (error as { message?: unknown }).message;
    if (typeof message === 'string' && message) return message;
  }
  const root = (errors as { root?: { server?: { message?: string } } }).root;
  if (root?.server?.message) return root.server.message;
  return serverError ?? null;
}
