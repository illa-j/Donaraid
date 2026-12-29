import type { MetadataRoute } from 'next';

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: 'Donaraid — AI Live Streamer',
    short_name: 'Donaraid',
    description:
      '3D AI characters that go live on TikTok Live and YouTube Live — performing for gifts, 24/7.',
    start_url: '/',
    display: 'standalone',
    background_color: '#0b1324',
    theme_color: '#0b1324',
    icons: [
      { src: '/icons/icon-64.png', sizes: '64x64', type: 'image/png' },
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
    ],
  };
}
