import type { Metadata } from 'next';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  buildAbsoluteUrl,
  buildPageMetadata,
  getSiteUrl,
} from '@/shared/lib/site';
import { InfoPage } from '../_components/layout/InfoPage';

export const metadata: Metadata = buildPageMetadata({
  title: 'Editorial Policy — Donaraid',
  description:
    'How Donaraid creates, reviews, corrects and updates the content published on its website.',
  path: '/editorial-policy',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function EditorialPolicyPage() {
  return (
    <InfoPage
      path="/editorial-policy"
      eyebrow="Company"
      title="EDITORIAL POLICY"
      description="How Donaraid writes, reviews and updates the information on this site — and how to tell us if something is wrong."
    >
      <h2>Who publishes this site</h2>
      <p>
        All editorial content on Donaraid is written and maintained by{' '}
        <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a>, the founder and sole developer
        of Donaraid. There is no separate newsroom or network of contributors at
        this stage.
      </p>

      <h2>Our content standards</h2>
      <ul>
        <li>
          <strong>Accurate product information:</strong> pages describing the
          Donaraid platform, pricing model and features should reflect what the
          product is actually planned or built to do, and be updated when those
          details change.
        </li>
        <li>
          <strong>No inflated claims:</strong> we avoid promising guaranteed
          earnings, reach or platform approval. Examples and demos are
          illustrative.
        </li>
        <li>
          <strong>Clear language:</strong> we explain technical topics in plain
          English and avoid hiding material limitations.
        </li>
        <li>
          <strong>Useful answers:</strong> FAQ and help content should answer
          the question first, then give context and links to related pages.
        </li>
      </ul>

      <h2>Independence and funding</h2>
      <p>
        Donaraid is an independent one-person project. We do not publish
        sponsored articles or paid links at this time, and we do not accept
        payment in exchange for positive coverage of third-party products. If
        the site adds sponsored content, affiliate links or advertising in the
        future, they will be clearly disclosed.
      </p>

      <h2>AI tools and review</h2>
      <p>
        AI-assisted tools may be used during development, design and drafting of
        the site. The final content and code are reviewed and published under
        the responsibility of {AUTHOR_NAME}. AI-generated illustrations or demo
        content are used as product demonstrations, not as documentary evidence.
      </p>

      <h2>Dates, updates and corrections</h2>
      <p>
        Pages show the date they were last updated. We review key pages when
        product details change. If you notice an error, outdated statement or
        broken link, email{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> with the
        page URL and a short description. Verified corrections are applied as
        soon as practical and the update date is revised.
      </p>

      <h2>Contact</h2>
      <p>
        Editorial questions, corrections and press inquiries can go to{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> or
        through the <a href="/contact">contact page</a>.
      </p>
    </InfoPage>
  );
}
