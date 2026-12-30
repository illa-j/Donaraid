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
  title: 'Privacy Policy — Donaraid',
  description:
    'How Donaraid handles waitlist emails, contact messages and technical data on this pre-launch website.',
  path: '/privacy',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function PrivacyPage() {
  return (
    <InfoPage
      path="/privacy"
      eyebrow="Legal"
      title="PRIVACY POLICY"
      description="This policy explains what information the Donaraid pre-launch website handles, why we use it and the choices you have."
    >
      <h2>Overview</h2>
      <p>
        This Privacy Policy applies to the Donaraid website (donadroid.cc) and
        the pre-launch features available on it, including the waitlist form,
        the interactive demo, the cost calculator and our contact email.
      </p>

      <h2>Information we handle</h2>
      <h3>Waitlist email address</h3>
      <p>
        When you submit the early-access waitlist form, your email address is
        validated in your browser and saved to your browser&apos;s local storage
        under the key <code>donaraid_waitlist</code>. At this pre-launch stage
        the address is{' '}
        <strong>not sent to or stored on Donaraid servers</strong>. It stays on
        your device until you clear your browser data or remove it.
      </p>
      <h3>Emails you send us</h3>
      <p>
        If you contact us at{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a>, we
        receive your email address, the content of your message and any
        attachments you choose to send so we can reply to you.
      </p>
      <h3>Technical data</h3>
      <p>
        Like most websites, our hosting and infrastructure providers may process
        limited technical data such as your IP address, browser type, requested
        URL, timestamps and security logs in order to deliver the site, prevent
        abuse and keep it reliable.
      </p>
      <h3>Local storage and cookies</h3>
      <p>
        The current site uses browser local storage only to remember your
        waitlist signup. We do not run advertising trackers or analytics cookies
        on this site. When we add analytics or a waitlist backend in the future,
        this policy will be updated before those features go live.
      </p>

      <h2>How we use information</h2>
      <ul>
        <li>To reply to your questions, support requests and feedback.</li>
        <li>To operate, secure and improve the website.</li>
        <li>
          Once a waitlist backend is connected, to contact you about early
          access and the launch of Donaraid.
        </li>
        <li>To comply with legal obligations and enforce our terms.</li>
      </ul>

      <h2>Sharing</h2>
      <p>
        We do not sell your personal information. We may share limited data with
        service providers that host the website and handle email on our behalf,
        or when required by law. Third-party links or embeds (for example videos
        or platform links) are governed by the privacy policies of those
        platforms.
      </p>

      <h2>Retention</h2>
      <p>
        Waitlist entries stored in your browser remain until you clear them.
        Support emails are kept only for as long as needed to handle your
        request and maintain reasonable business records. Server logs are kept
        for a limited period for security and reliability.
      </p>

      <h2>Your choices and rights</h2>
      <p>
        You can clear your local waitlist entry at any time by deleting site
        data or running{' '}
        <code>localStorage.removeItem(&apos;donaraid_waitlist&apos;)</code> in
        your browser console. If you have contacted us by email, you can ask us
        to access, correct or delete the information you sent. Depending on
        where you live, you may have additional rights under applicable privacy
        laws; contact us to exercise them.
      </p>

      <h2>Children</h2>
      <p>
        This site and the Donaraid platform are not directed to children under
        13, and we do not knowingly collect personal information from them. If
        you believe a child has sent us information, email{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> so we can
        remove it.
      </p>

      <h2>Changes to this policy</h2>
      <p>
        We may update this policy as the website and the product evolve. The
        updated version will be posted on this page with a new update date.
      </p>

      <h2>Contact</h2>
      <p>
        For privacy questions or requests, email{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a>. Donaraid
        is built and maintained by <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a>.
      </p>
    </InfoPage>
  );
}
