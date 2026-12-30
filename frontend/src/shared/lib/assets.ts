/**
 * The API validates model preview URLs as absolute http(s) URLs with a domain.
 * Local demo assets are packaged under /characters on the web app, so rewrite
 * placeholder/local absolute URLs back to the same-origin path before loading.
 */
export function localAssetUrl(
  value: string | null | undefined,
  fallback: string,
): string {
  const trimmed = value?.trim();
  if (!trimmed) return fallback;
  if (
    trimmed.startsWith('/') ||
    trimmed.startsWith('data:') ||
    trimmed.startsWith('blob:')
  ) {
    return trimmed;
  }
  try {
    const parsed = new URL(
      trimmed,
      typeof window !== 'undefined'
        ? window.location.origin
        : 'http://localhost',
    );
    if (
      parsed.hostname === 'cdn.donaraid.example' ||
      ((parsed.hostname === 'localhost' || parsed.hostname === '127.0.0.1') &&
        parsed.pathname.startsWith('/characters/'))
    ) {
      return `${parsed.pathname}${parsed.search}`;
    }
    return trimmed;
  } catch {
    return trimmed;
  }
}
