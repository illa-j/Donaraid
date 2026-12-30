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
import { InfoPage } from '../_components/layout/InfoPage';

export const metadata: Metadata = buildPageMetadata({
  title: 'About Donaraid — 3D AI Live Streamer',
  description:
    'Learn what Donaraid is, how the 3D AI live-streamer platform works and who is building it.',
  path: '/about',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function AboutPage() {
  const siteUrl = getSiteUrl();
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'AboutPage',
    name: 'About Donaraid',
    url: buildAbsoluteUrl(siteUrl, '/about'),
    mainEntity: {
      '@type': 'Organization',
      name: SITE_NAME,
      url: buildAbsoluteUrl(siteUrl, '/'),
      email: 'support@donadroid.cc',
      founder: {
        '@type': 'Person',
        name: AUTHOR_NAME,
        url: buildAbsoluteUrl(siteUrl, AUTHOR_PATH),
      },
    },
  };

  return (
    <InfoPage
      path="/about"
      eyebrow="About"
      title="BUILT TO MAKE LIVE STREAMS COME ALIVE."
      description="Donaraid is a pre-launch platform for 3D AI characters that go live on TikTok Live and YouTube Live, react to gifts and keep the show going 24/7."
      jsonLd={jsonLd}
    >
      <p>
        Donaraid is being built for creators who want a live presence without
        sitting in front of a camera for hours. A 3D AI character hosts the
        stream, performs an animation whenever a viewer sends a gift, talks to
        chat and keeps the show running around the clock — no camera, microphone
        or OBS required.
      </p>

      <h2>What Donaraid does</h2>
      <ul>
        <li>
          <strong>Runs 24/7 live streams</strong> on TikTok Live and YouTube
          Live with a fully 3D character on screen.
        </li>
        <li>
          <strong>Reacts to gifts</strong> by mapping each gift to a matching
          animation, from a wave and a kiss to a dance or a spin jump.
        </li>
        <li>
          <strong>Talks with chat</strong> using a conversational AI layer
          designed for live-stream audiences.
        </li>
        <li>
          <strong>Works as pay-as-you-go</strong> — you top up a balance and pay
          only for the live minutes you actually use. No subscription.
        </li>
      </ul>

      <h2>How it works</h2>
      <ol>
        <li>
          <strong>Pick a character or create your own.</strong> Start with a
          ready-made 3D robot or turn a single idea into a character with a 3D
          model and a full animation pack.
        </li>
        <li>
          <strong>Map gifts to animations.</strong> Choose what happens when
          viewers send roses, rockets or other gifts, then let the character
          perform in real time.
        </li>
        <li>
          <strong>Go live.</strong> Connect your TikTok Live or YouTube Live
          channel and let the autopilot keep the stream moving while you are
          away.
        </li>
      </ol>

      <h2>Who is behind Donaraid</h2>
      <p>
        Donaraid is an independent project built by one person —{' '}
        <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a>, {AUTHOR_ROLE.toLowerCase()} of
        Donaraid. You can read more about the author on the{' '}
        <a href={AUTHOR_PATH}>{AUTHOR_NAME} profile page</a> and check how this
        site is written and maintained in our{' '}
        <a href="/editorial-policy">editorial policy</a>.
      </p>

      <h2>Principles</h2>
      <ul>
        <li>
          <strong>Expressive characters:</strong> every character should feel
          alive on stream, not like a static overlay.
        </li>
        <li>
          <strong>Clear pricing:</strong> pay for the airtime you use and keep
          the cost calculator transparent.
        </li>
        <li>
          <strong>Safe live content:</strong> creators and characters are
          expected to follow our{' '}
          <a href="/content-guidelines">content guidelines</a> and platform
          rules.
        </li>
        <li>
          <strong>Early access, honestly framed:</strong> the product is in
          pre-launch. The waitlist gets early access news and 60 free live
          minutes at launch.
        </li>
      </ul>

      <p>
        Questions about the project? <a href="/contact">Contact Donaraid</a> or
        email <a href="mailto:support@donadroid.cc">support@donadroid.cc</a>.
      </p>
    </InfoPage>
  );
}
