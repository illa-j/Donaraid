import type { Metadata } from 'next';
import Link from 'next/link';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  SITE_NAME,
  SUPPORT_EMAIL,
  buildAbsoluteUrl,
  buildPageMetadata,
  getSiteUrl,
} from '@/shared/lib/site';
import { InfoPage } from '../_components/layout/InfoPage';

export const metadata: Metadata = buildPageMetadata({
  title: 'Contact Donaraid — Support & Inquiries',
  description:
    'Get in touch with the Donaraid team for product questions, early access, privacy requests, press or partnerships.',
  path: '/contact',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function ContactPage() {
  const siteUrl = getSiteUrl();
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'ContactPage',
    name: 'Contact Donaraid',
    url: buildAbsoluteUrl(siteUrl, '/contact'),
    mainEntity: {
      '@type': 'Organization',
      name: SITE_NAME,
      url: buildAbsoluteUrl(siteUrl, '/'),
      email: SUPPORT_EMAIL,
      contactPoint: {
        '@type': 'ContactPoint',
        contactType: 'customer support',
        email: SUPPORT_EMAIL,
      },
    },
  };

  return (
    <InfoPage
      path="/contact"
      jsonLd={jsonLd}
      eyebrow="Contact"
      title="TALK TO A HUMAN."
      description="Questions about Donaraid, early access, privacy or a bug on the site? Email is our main support channel while we are in pre-launch."
    >
      <h2>Email support</h2>
      <div className="info-note">
        <p>
          Write to <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a> and
          include as much context as you can so we can help quickly.
        </p>
      </div>

      <h2>What to include</h2>
      <ul>
        <li>
          <strong>Product or early access:</strong> the email you used for the
          waitlist and the question you have.
        </li>
        <li>
          <strong>Site bug:</strong> the page URL, what you expected to happen,
          what happened instead, and your browser or device if relevant.
        </li>
        <li>
          <strong>Privacy request:</strong> the email address you contacted us
          from and the request you want to make.
        </li>
        <li>
          <strong>Press or partnerships:</strong> your name, publication or
          company, and a short summary of the request.
        </li>
      </ul>

      <h2>Helpful pages</h2>
      <ul>
        <li>
          Check the <Link href="/#faq">Donaraid FAQ</Link> for answers about
          characters, platforms, pricing and the waitlist.
        </li>
        <li>
          Read the <a href="/privacy">privacy policy</a> to see how website and
          waitlist information is handled.
        </li>
        <li>
          Review the <a href="/terms">terms of service</a> and{' '}
          <a href="/content-guidelines">content guidelines</a>.
        </li>
      </ul>

      <p>
        Donaraid is built by <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a>, an
        independent developer. There is no phone support line or public office
        address at this stage — email is the best way to reach us.
      </p>
    </InfoPage>
  );
}
