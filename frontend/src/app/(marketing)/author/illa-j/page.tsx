import type { Metadata } from 'next';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  AUTHOR_ROLE,
  SITE_NAME,
  buildAbsoluteUrl,
  buildPageMetadata,
  getSiteUrl,
} from '@/shared/lib/site';
import { InfoPage } from '../../_components/layout/InfoPage';

export const metadata: Metadata = buildPageMetadata({
  title: 'illa-j — Founder & Developer of Donaraid',
  description:
    'illa-j is the founder, designer and developer behind Donaraid, a 3D AI live-streamer platform for TikTok Live and YouTube Live.',
  path: AUTHOR_PATH,
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function AuthorPage() {
  const siteUrl = getSiteUrl();
  const authorUrl = buildAbsoluteUrl(siteUrl, AUTHOR_PATH);
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'Person',
    name: AUTHOR_NAME,
    url: authorUrl,
    jobTitle: AUTHOR_ROLE,
    description:
      'Founder and developer of Donaraid, a 3D AI live-streamer platform for TikTok Live and YouTube Live.',
    worksFor: {
      '@type': 'Organization',
      name: SITE_NAME,
      url: buildAbsoluteUrl(siteUrl, '/'),
    },
    mainEntityOfPage: authorUrl,
  };

  return (
    <InfoPage
      path="/author/illa-j"
      eyebrow="Author"
      title="ILLA-J"
      description="Founder and developer of Donaraid — building a platform for 3D AI characters that host live streams, react to gifts and keep the show going 24/7."
      jsonLd={jsonLd}
    >
      <h2>About illa-j</h2>
      <p>
        illa-j is the founder and sole developer behind Donaraid. The project
        started with a simple goal: make it possible for anyone to put a
        responsive 3D character on a live stream without setting up a camera,
        microphone or broadcasting software.
      </p>
      <p>
        As a one-person team, illa-j handles product design, 3D character
        tooling, the web platform and the site you are reading now.
      </p>

      <h2>Focus areas</h2>
      <ul>
        <li>
          <strong>3D AI characters:</strong> rigging, animation clips and a
          gift-to-animation system that feels immediate on stream.
        </li>
        <li>
          <strong>Live-stream automation:</strong> keeping TikTok Live and
          YouTube Live streams running reliably around the clock.
        </li>
        <li>
          <strong>Creator experience:</strong> simple pricing, clear controls
          and a fast landing experience with an interactive 3D demo.
        </li>
      </ul>

      <h2>Editorial responsibility</h2>
      <p>
        All pages on this site are published under the name illa-j. Read the{' '}
        <a href="/editorial-policy">editorial policy</a> to see how content is
        researched, reviewed and updated, or visit the{' '}
        <a href="/about">about page</a> for more on Donaraid.
      </p>

      <h2>Contact</h2>
      <p>
        For product questions, press, partnerships or corrections, email{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> or use
        the <a href="/contact">contact page</a>.
      </p>
    </InfoPage>
  );
}
