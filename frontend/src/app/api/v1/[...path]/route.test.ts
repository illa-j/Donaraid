import http from 'node:http';
import type { AddressInfo } from 'node:net';
import { http as mswHttp, passthrough } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { server as mswServer } from '@/shared/test/mocks/server';
import { DELETE, GET, HEAD, PATCH, POST } from './route';

const context = (path: string[]) => ({
  params: Promise.resolve({ path }),
});

interface CapturedRequest {
  readonly method: string | undefined;
  readonly url: string | undefined;
  readonly headers: http.IncomingHttpHeaders;
  readonly body: string;
}

interface ResponseConfig {
  readonly status: number;
  readonly headers: http.OutgoingHttpHeaders;
  readonly body: string;
}

describe('API proxy route', () => {
  const originalUrl = process.env.API_INTERNAL_URL;
  let server: http.Server;
  let baseUrl: string;
  let captured: CapturedRequest | null;
  let responseConfig: ResponseConfig;

  beforeEach(async () => {
    mswServer.use(mswHttp.all('*', () => passthrough()));
    captured = null;
    responseConfig = {
      status: 200,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ok: true }),
    };
    server = http.createServer((request, response) => {
      const chunks: Buffer[] = [];
      request.on('data', (chunk: Buffer) => chunks.push(chunk));
      request.on('end', () => {
        captured = {
          method: request.method,
          url: request.url,
          headers: request.headers,
          body: Buffer.concat(chunks).toString('utf8'),
        };
        response.writeHead(responseConfig.status, responseConfig.headers);
        response.end(responseConfig.body);
      });
    });
    await new Promise<void>((resolve) => {
      server.listen(0, '127.0.0.1', resolve);
    });
    const address = server.address() as AddressInfo;
    baseUrl = `http://127.0.0.1:${address.port}`;
    process.env.API_INTERNAL_URL = baseUrl;
  });

  afterEach(async () => {
    mswServer.resetHandlers();
    if (originalUrl === undefined) delete process.env.API_INTERNAL_URL;
    else process.env.API_INTERNAL_URL = originalUrl;
    if (server.listening) {
      await new Promise<void>((resolve, reject) => {
        server.close((error) => (error ? reject(error) : resolve()));
      });
    }
  });

  it('forwards path, query, cookies, CSRF and the public Host header', async () => {
    responseConfig = {
      status: 200,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ id: 'u1' }),
    };
    const request = new Request(
      'http://app.test/api/v1/users/me?include=wallet',
      {
        method: 'GET',
        headers: {
          host: 'app.test:3001',
          cookie: 'donaraid_access=token; donaraid_csrf=csrf-1',
          'x-csrf-token': 'csrf-1',
        },
      },
    );

    const response = await GET(request, context(['users', 'me']));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ id: 'u1' });
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(captured?.method).toBe('GET');
    expect(captured?.url).toBe('/api/v1/users/me?include=wallet');
    expect(captured?.headers.host).toBe('app.test:3001');
    expect(captured?.headers.cookie).toContain('donaraid_access=token');
    expect(captured?.headers['x-csrf-token']).toBe('csrf-1');
    expect(captured?.headers['accept-encoding']).toBeUndefined();
  });

  it('preserves multiple Set-Cookie headers from OAuth redirects', async () => {
    responseConfig = {
      status: 302,
      headers: {
        location: 'https://accounts.google.com/o/oauth2/v2/auth',
        'cache-control': 'no-store',
        'set-cookie': [
          'donaraid_access=abc; Path=/api/v1; HttpOnly; SameSite=lax',
          'donaraid_csrf=xyz; Path=/; SameSite=lax',
        ],
      },
      body: '',
    };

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
    responseConfig = {
      status: 200,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ updated: true }),
    };
    const payload = JSON.stringify({ is_active: false });
    const response = await PATCH(
      new Request('http://app.test/api/v1/users/me/overlays/ovl-1', {
        method: 'PATCH',
        headers: { 'content-type': 'application/json' },
        body: payload,
      }),
      context(['users', 'me', 'overlays', 'ovl-1']),
    );
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ updated: true });
    expect(captured?.method).toBe('PATCH');
    expect(captured?.body).toBe(payload);
    expect(captured?.headers['content-type']).toBe('application/json');
    expect(captured?.headers['content-length']).toBe(
      String(Buffer.byteLength(payload)),
    );

    responseConfig = { status: 204, headers: {}, body: '' };
    const empty = await POST(
      new Request(
        'http://app.test/api/v1/users/me/overlays/ovl-1/rotate-token',
        { method: 'POST' },
      ),
      context(['users', 'me', 'overlays', 'ovl-1', 'rotate-token']),
    );
    expect(empty.status).toBe(204);
    expect(await empty.text()).toBe('');

    responseConfig = { status: 204, headers: {}, body: '' };
    const deleted = await DELETE(
      new Request('http://app.test/api/v1/users/me/characters/char-1', {
        method: 'DELETE',
      }),
      context(['users', 'me', 'characters', 'char-1']),
    );
    expect(deleted.status).toBe(204);
  });

  it('falls back to the request URL host and suppresses HEAD bodies', async () => {
    responseConfig = {
      status: 200,
      headers: { 'content-type': 'text/plain' },
      body: 'must not be returned',
    };
    const response = await HEAD(
      new Request('http://fallback.test/api/v1/users/me', {
        method: 'HEAD',
      }),
      context(['users', 'me']),
    );
    expect(response.status).toBe(200);
    expect(await response.text()).toBe('');
    expect(captured?.method).toBe('HEAD');
    expect(captured?.headers.host).toBe('fallback.test');
  });

  it('rejects traversal segments and errors with 400/502/500', async () => {
    const bad = await GET(
      new Request('http://app.test/api/v1/..%2Fadmin'),
      context(['..', 'admin']),
    );
    expect(bad.status).toBe(400);
    expect(captured).toBeNull();

    const empty = await GET(new Request('http://app.test/api/v1'), context([]));
    expect(empty.status).toBe(400);

    process.env.API_INTERNAL_URL = 'http://127.0.0.1:1';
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
