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
  title: 'Terms of Service — Donaraid',
  description:
    'The terms that apply to using the Donaraid pre-launch website, waitlist and interactive demo.',
  path: '/terms',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function TermsPage() {
  return (
    <InfoPage
      path="/terms"
      eyebrow="Legal"
      title="TERMS OF SERVICE"
      description="These terms apply when you access the Donaraid pre-launch website, join the waitlist or use the interactive demo."
    >
      <h2>1. Acceptance of these terms</h2>
      <p>
        By accessing or using donadroid.cc (the &quot;Site&quot;), you agree to
        these Terms of Service and our <a href="/privacy">Privacy Policy</a>. If
        you do not agree, please do not use the Site.
      </p>

      <h2>2. Pre-launch website</h2>
      <p>
        Donaraid is currently in development. The Site presents the planned
        product, demonstrations, character previews and a waitlist. Features,
        animations, platforms, pricing and availability shown on the Site are
        illustrative and may change before launch. Nothing on the Site is an
        offer, guarantee or commitment to provide a live service on particular
        terms.
      </p>

      <h2>3. Waitlist and early access</h2>
      <p>
        Joining the waitlist does not guarantee access to Donaraid or any
        particular launch date. The current waitlist form stores your email in
        your browser as described in the Privacy Policy. At launch, early access
        participants are expected to receive early news and 60 free live
        minutes, subject to any launch terms and fair-use limits.
      </p>

      <h2>4. Calculator and pricing estimates</h2>
      <p>
        The cost calculator is provided for planning purposes only. Estimates
        are based on the figures shown on the Site and do not create a binding
        price. Actual charges will depend on the final plan, usage and terms
        published at launch.
      </p>

      <h2>5. Acceptable use</h2>
      <p>You agree not to:</p>
      <ul>
        <li>use the Site for unlawful, harmful or fraudulent purposes;</li>
        <li>
          attempt to disrupt, overload, probe or bypass the security of the Site
          or its hosting infrastructure;
        </li>
        <li>
          scrape, copy or redistribute large parts of the Site or its assets
          without permission;
        </li>
        <li>
          impersonate Donaraid, its author or any other person in a misleading
          way.
        </li>
      </ul>
      <p>
        Content created for or through the Donaraid platform will also be
        subject to our <a href="/content-guidelines">Content Guidelines</a>.
      </p>

      <h2>6. Intellectual property</h2>
      <p>
        The Site, including its text, visual design, pixel art, 3D models,
        animation clips, code and the Donaraid name and logos, is owned by
        Donaraid and its author <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a> unless
        otherwise stated. You may view the Site for personal and business
        evaluation, but you may not copy, modify, distribute or create
        derivative works from its assets without prior written permission.
      </p>

      <h2>7. Third-party links and platforms</h2>
      <p>
        The Site may link to third-party websites or platforms such as TikTok or
        YouTube. We do not control those services and are not responsible for
        their content, policies or availability. Using them is subject to their
        own terms.
      </p>

      <h2>8. Disclaimer of warranties</h2>
      <p>
        The Site is provided on an &quot;as is&quot; and &quot;as
        available&quot; basis. To the maximum extent permitted by applicable
        law, we disclaim all warranties, express or implied, including
        warranties of merchantability, fitness for a particular purpose and
        non-infringement. We do not guarantee that the Site will be
        uninterrupted, error-free or free of harmful components.
      </p>

      <h2>9. Limitation of liability</h2>
      <p>
        To the maximum extent permitted by applicable law, Donaraid and its
        author will not be liable for any indirect, incidental, special,
        consequential or punitive damages, or for any loss of profits, data,
        goodwill or business opportunity arising from your use of the Site.
        Nothing in these terms limits liability that cannot be limited by law.
      </p>

      <h2>10. Changes and contact</h2>
      <p>
        We may update these terms as the Site and product change. The revised
        version will be posted on this page with a new update date. Questions
        about these terms can be sent to{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> or
        through the <a href="/contact">contact page</a>.
      </p>
    </InfoPage>
  );
}
