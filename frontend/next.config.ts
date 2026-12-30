import type { NextConfig } from 'next';

// Emitted on every response. Next.js hashes hydration payloads inline, and the
// Meshopt WASM decoder used by the 3D model needs 'wasm-unsafe-eval'.
const wsOrigin = (process.env.NEXT_PUBLIC_WS_ORIGIN ?? '').trim();
const wsSources = new Set<string>([
  'http://localhost:8000',
  'ws://localhost:8000',
  'http://127.0.0.1:8000',
  'ws://127.0.0.1:8000',
]);
if (wsOrigin) {
  const normalized = wsOrigin.replace(/\/+$/, '');
  wsSources.add(normalized);
  if (normalized.startsWith('https://')) {
    wsSources.add(`wss://${normalized.slice('https://'.length)}`);
  } else if (normalized.startsWith('http://')) {
    wsSources.add(`ws://${normalized.slice('http://'.length)}`);
  } else if (normalized.startsWith('wss://')) {
    wsSources.add(`https://${normalized.slice('wss://'.length)}`);
  } else if (normalized.startsWith('ws://')) {
    wsSources.add(`http://${normalized.slice('ws://'.length)}`);
  }
}

const contentSecurityPolicy = [
  "default-src 'self'",
  "base-uri 'self'",
  "object-src 'none'",
  "frame-ancestors 'self'",
  "form-action 'self'",
  // https: lets open scene presets use remote background images.
  "img-src 'self' data: blob: https:",
  // Uploaded/local videos use blob:, linked video backgrounds may be https:.
  "media-src 'self' blob: https:",
  "font-src 'self' data:",
  "style-src 'self' 'unsafe-inline'",
  "script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'",
  // THREE's GLTFLoader fetches embedded WebP textures through blob: URLs.
  // The public overlay WebSocket connects directly to the API origin.
  `connect-src 'self' blob: data: ${[...wsSources].join(' ')}`,
  "worker-src 'self' blob:",
  "manifest-src 'self'",
].join('; ');

const securityHeaders = [
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'X-Frame-Options', value: 'SAMEORIGIN' },
  {
    key: 'Cross-Origin-Opener-Policy',
    value: 'same-origin-allow-popups',
  },
  {
    key: 'Referrer-Policy',
    value: 'strict-origin-when-cross-origin',
  },
  {
    key: 'Permissions-Policy',
    value: 'camera=(), microphone=(), geolocation=()',
  },
  {
    key: 'Strict-Transport-Security',
    value: 'max-age=31536000; includeSubDomains; preload',
  },
  { key: 'Content-Security-Policy', value: contentSecurityPolicy },
];

const nextConfig: NextConfig = {
  // Standalone server bundle for container / PaaS deployment.
  output: 'standalone',
  poweredByHeader: false,
  reactStrictMode: true,
  // Keep the project free of auto-generated agent/upgrade markdown files.
  agentRules: false,
  cacheComponents: true,
  partialPrefetching: true,
  reactCompiler: true,
  experimental: {
    agentUpgrade: false,
  },
  turbopack: {
    rules: {
      '*.css': {
        loaders: ['@tailwindcss/turbopack'],
        as: '*.css',
      },
    },
  },
  async headers() {
    return [
      {
        source: '/:path*',
        headers: securityHeaders,
      },
      {
        // The 3D model is large but changes rarely; let repeat visits reuse it.
        source: '/characters/:path*',
        headers: [
          {
            key: 'Cache-Control',
            value: 'public, max-age=86400, stale-while-revalidate=604800',
          },
        ],
      },
      {
        source: '/icons/:path*',
        headers: [
          {
            key: 'Cache-Control',
            value: 'public, max-age=604800, stale-while-revalidate=86400',
          },
        ],
      },
      {
        source: '/og-image.jpg',
        headers: [
          {
            key: 'Cache-Control',
            value: 'public, max-age=604800, stale-while-revalidate=86400',
          },
        ],
      },
    ];
  },
};

export default nextConfig;
