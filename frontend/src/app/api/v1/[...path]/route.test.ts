import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DELETE, GET, PATCH, POST } from './route';

const context = (path: string[]) => ({
  params: Promise.resolve({ path }),
});

describe('API proxy route', () => {
  const originalUrl = process.env.API_INTERNAL_URL;
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    process.env.API_INTERNAL_URL = 'http://api.internal:8000';
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    if (originalUrl === undefined) delete process.env.API_INTERNAL_URL;
    else process.env.API_INTERNAL_URL = originalUrl;
  });

  it('forwards path, query, cookies and CSRF headers', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ id: 'u1' }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );
    const request = new Request(
      'http://app.test/api/v1/users/me?include=wallet',
      {
        method: 'GET',
        headers: {
          cookie: 'donaraid_access=token; donaraid_csrf=csrf-1',
          'x-csrf-token': 'csrf-1',
        },
      },
    );

    const response = await GET(request, context(['users', 'me']));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ id: 'u1' });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe('http://api.internal:8000/api/v1/users/me?include=wallet');
    expect(init.method).toBe('GET');
    expect(init.redirect).toBe('manual');
    const headers = init.headers as Headers;
    expect(headers.get('cookie')).toContain('donaraid_access=token');
    expect(headers.get('x-csrf-token')).toBe('csrf-1');
    expect(headers.get('host')).toBeNull();
  });

  it('preserves multiple Set-Cookie headers from OAuth redirects', async () => {
    const upstreamHeaders = new Headers({
      location: 'https://accounts.google.com/o/oauth2/v2/auth',
      'cache-control': 'no-store',
    });
    upstreamHeaders.append(
      'set-cookie',
      'donaraid_access=abc; Path=/api/v1; HttpOnly; SameSite=lax',
    );
    upstreamHeaders.append(
      'set-cookie',
      'donaraid_csrf=xyz; Path=/; SameSite=lax',
    );
    fetchMock.mockResolvedValueOnce(
      new Response(null, { status: 302, headers: upstreamHeaders }),
    );

    const response = await GET(
      new Request('http://app.test/api/v1/users/auth/google/start'),
      context(['users', 'auth', 'google', 'start']),
    );
    expect(response.status).toBe(302);
    expect(response.headers.get('location')).toBe(
      'https://accounts.google.com/o/oauth2/v2/auth',
    );
    const cookies = response.headers.getSetCookie();
    expect(cookies).toHaveLength(2);
    expect(cookies.join('|')).toContain('donaraid_access=abc');
    expect(cookies.join('|')).toContain('donaraid_csrf=xyz');
    expect(response.headers.get('cache-control')).toBe('no-store');
  });

  it('forwards mutation body and handles 204 responses', async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    const response = await PATCH(
      new Request('http://app.test/api/v1/users/me/overlays/ovl-1', {
        method: 'PATCH',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ is_active: false }),
      }),
      context(['users', 'me', 'overlays', 'ovl-1']),
    );
    expect(response.status).toBe(204);
    expect(await response.text()).toBe('');
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(init.method).toBe('PATCH');
    expect(Buffer.from(init.body as ArrayBuffer).toString()).toBe(
      JSON.stringify({ is_active: false }),
    );

    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    await POST(
      new Request(
        'http://app.test/api/v1/users/me/overlays/ovl-1/rotate-token',
        {
          method: 'POST',
        },
      ),
      context(['users', 'me', 'overlays', 'ovl-1', 'rotate-token']),
    );
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    await DELETE(
      new Request('http://app.test/api/v1/users/me/characters/char-1', {
        method: 'DELETE',
      }),
      context(['users', 'me', 'characters', 'char-1']),
    );
  });

  it('rejects traversal segments and returns 502 when upstream fails', async () => {
    const bad = await GET(
      new Request('http://app.test/api/v1/..%2Fadmin'),
      context(['..', 'admin']),
    );
    expect(bad.status).toBe(400);
    expect(fetchMock).not.toHaveBeenCalled();

    fetchMock.mockRejectedValueOnce(new TypeError('fetch failed'));
    const unavailable = await GET(
      new Request('http://app.test/api/v1/users/me'),
      context(['users', 'me']),
    );
    expect(unavailable.status).toBe(502);
    expect(await unavailable.json()).toEqual({
      detail: 'API service is unavailable.',
    });

    process.env.API_INTERNAL_URL = 'http://[invalid';
    const misconfigured = await GET(
      new Request('http://app.test/api/v1/users/me'),
      context(['users', 'me']),
    );
    expect(misconfigured.status).toBe(500);
  });
});
