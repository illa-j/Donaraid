import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  ApiError,
  CSRF_COOKIE_NAME,
  apiDelete,
  apiGet,
  apiPatch,
  apiPost,
  apiPostForm,
} from './client';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('api client (cookie + CSRF + refresh)', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    window.localStorage.clear();
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-token-1; path=/`;
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = `${CSRF_COOKIE_NAME}=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT`;
  });

  it('sends cookies and the CSRF header on mutations but not on GET', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ ok: true }));
    await apiGet('/users/me');

    const [getUrl, getInit] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(getUrl).toBe('/api/v1/users/me');
    expect(getInit.credentials).toBe('include');
    expect((getInit.headers as Headers).get('X-CSRF-Token')).toBeNull();

    fetchMock.mockResolvedValueOnce(jsonResponse({ id: 'c1' }, 201));
    await apiPost('/users/me/characters', { name: 'Hero' });

    const [postUrl, postInit] = fetchMock.mock.calls[1] as [
      string,
      RequestInit,
    ];
    expect(postUrl).toBe('/api/v1/users/me/characters');
    expect((postInit.headers as Headers).get('X-CSRF-Token')).toBe(
      'csrf-token-1',
    );
    expect(postInit.body).toBe(JSON.stringify({ name: 'Hero' }));
  });

  it('sends multipart FormData with CSRF and idempotency headers', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ id: 'gen-1' }, 201));
    const form = new FormData();
    form.append('prompt', 'Moon robot');
    form.append(
      'image',
      new File(['image-bytes'], 'photo.png', { type: 'image/png' }),
    );

    await apiPostForm('/users/me/generations/character', form, {
      headers: { 'Idempotency-Key': 'idem-1' },
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = init.headers as Headers;
    expect(url).toBe('/api/v1/users/me/generations/character');
    expect(init.body).toBe(form);
    expect(headers.get('Content-Type')).toBeNull();
    expect(headers.get('X-CSRF-Token')).toBe('csrf-token-1');
    expect(headers.get('Idempotency-Key')).toBe('idem-1');
  });

  it('handles 204 responses and serializes query parameters', async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const result = await apiPatch('/users/me/overlays/ovl-1', {
      is_active: false,
    });
    expect(result).toBeUndefined();

    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    await apiDelete('/users/me/items', {
      query: { limit: 10, empty: '', missing: undefined },
    });
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      '/api/v1/users/me/items?limit=10',
    );
  });

  it('refreshes once for concurrent 401s and retries with updated cookies', async () => {
    let refreshCalls = 0;
    fetchMock.mockImplementation(async (url: string) => {
      if (url.endsWith('/users/auth/refresh')) {
        refreshCalls += 1;
        return new Response(null, { status: 204 });
      }
      const callsForUrl = fetchMock.mock.calls.filter(
        ([calledUrl]) => calledUrl === url,
      ).length;
      return callsForUrl === 1
        ? jsonResponse({ detail: 'Expired' }, 401)
        : jsonResponse({ id: 'u1' });
    });

    const [first, second] = await Promise.all([
      apiGet<{ id: string }>('/users/me'),
      apiGet<{ id: string }>('/users/me/wallet'),
    ]);

    expect(first).toEqual({ id: 'u1' });
    expect(second).toEqual({ id: 'u1' });
    expect(refreshCalls).toBe(1);
    const refreshCall = fetchMock.mock.calls.find(([url]) =>
      String(url).endsWith('/users/auth/refresh'),
    );
    expect(refreshCall?.[1]).toMatchObject({
      method: 'POST',
      credentials: 'include',
    });
  });

  it('maps FastAPI validation errors to ApiError with field messages', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          detail: [
            {
              loc: ['body', 'name'],
              msg: 'String should have at least 1 character',
              type: 'string_too_short',
            },
          ],
        },
        422,
      ),
    );
    const error = await apiGet('/users/me/characters').catch(
      (cause: unknown) => cause,
    );
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      name: 'ApiError',
      status: 422,
      message: 'String should have at least 1 character',
      fieldErrors: { name: 'String should have at least 1 character' },
    });
  });
});
