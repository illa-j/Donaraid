const DEFAULT_API_INTERNAL_URL = 'http://127.0.0.1:8000';

const REQUEST_HEADERS_TO_SKIP = new Set([
  'host',
  'connection',
  'content-length',
  'accept-encoding',
  'transfer-encoding',
  'keep-alive',
  'upgrade',
  'te',
  'trailer',
  'proxy-authorization',
  'proxy-connection',
]);

const RESPONSE_HEADERS_TO_SKIP = new Set([
  'content-encoding',
  'content-length',
  'transfer-encoding',
  'connection',
  'keep-alive',
  'upgrade',
  'te',
  'trailer',
]);

interface RouteContext {
  readonly params: Promise<{ readonly path: string[] }>;
}

function getApiInternalUrl(): string {
  const configured = (process.env.API_INTERNAL_URL ?? '').trim();
  return (configured || DEFAULT_API_INTERNAL_URL).replace(/\/+$/, '');
}

function errorResponse(status: number, detail: string): Response {
  return Response.json({ detail }, { status });
}

async function proxyRequest(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  const { path } = await context.params;
  if (
    !path.length ||
    path.some(
      (segment) =>
        !segment ||
        segment === '.' ||
        segment === '..' ||
        segment.includes('/') ||
        segment.includes('\\'),
    )
  ) {
    return errorResponse(400, 'Invalid API path.');
  }

  const incomingUrl = new URL(request.url);
  let upstreamUrl: string;
  try {
    upstreamUrl = `${getApiInternalUrl()}/api/v1/${path
      .map((segment) => encodeURIComponent(segment))
      .join('/')}${incomingUrl.search}`;
    new URL(upstreamUrl);
  } catch {
    return errorResponse(500, 'API proxy is not configured correctly.');
  }

  const method = request.method.toUpperCase();
  const upstreamHeaders = new Headers();
  request.headers.forEach((value, key) => {
    if (!REQUEST_HEADERS_TO_SKIP.has(key.toLowerCase())) {
      upstreamHeaders.append(key, value);
    }
  });

  let body: ArrayBuffer | undefined;
  if (method !== 'GET' && method !== 'HEAD') {
    body = await request.arrayBuffer();
  }

  let upstream: Response;
  try {
    upstream = await fetch(upstreamUrl, {
      method,
      headers: upstreamHeaders,
      body,
      redirect: 'manual',
      cache: 'no-store',
      signal: request.signal,
    });
  } catch {
    return errorResponse(502, 'API service is unavailable.');
  }

  const responseHeaders = new Headers();
  const setCookies =
    typeof upstream.headers.getSetCookie === 'function'
      ? upstream.headers.getSetCookie()
      : [];
  upstream.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (
      !RESPONSE_HEADERS_TO_SKIP.has(lower) &&
      lower !== 'set-cookie' &&
      lower !== 'cache-control'
    ) {
      responseHeaders.append(key, value);
    }
  });
  if (setCookies.length > 0) {
    for (const cookie of setCookies) {
      responseHeaders.append('set-cookie', cookie);
    }
  } else {
    const cookie = upstream.headers.get('set-cookie');
    if (cookie) responseHeaders.append('set-cookie', cookie);
  }
  responseHeaders.set(
    'cache-control',
    upstream.headers.get('cache-control') ?? 'no-store',
  );

  const emptyBody =
    upstream.status === 204 ||
    upstream.status === 205 ||
    upstream.status === 304 ||
    method === 'HEAD';
  const payload = emptyBody ? null : await upstream.arrayBuffer();
  return new Response(payload, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export function GET(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function POST(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function PUT(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function PATCH(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function DELETE(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function OPTIONS(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}

export function HEAD(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return proxyRequest(request, context);
}
