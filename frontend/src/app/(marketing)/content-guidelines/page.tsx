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
  title: 'Content Guidelines — Donaraid',
  description:
    'Rules for AI characters, livestreams, gifts, chat interactions and user content on Donaraid.',
  path: '/content-guidelines',
  authors: [
    { name: AUTHOR_NAME, url: buildAbsoluteUrl(getSiteUrl(), AUTHOR_PATH) },
  ],
});

export default function ContentGuidelinesPage() {
  return (
    <InfoPage
      path="/content-guidelines"
      eyebrow="Legal"
      title="CONTENT GUIDELINES"
      description="Donaraid is built for creative, expressive AI live streams. These rules keep the platform safe for creators, viewers and the wider live-streaming community."
    >
      <h2>Scope</h2>
      <p>
        These guidelines apply to everything connected with a Donaraid character
        or stream: 3D models, avatars, voices, animation clips, chat responses,
        prompts, uploads, gift mappings and any content you publish using the
        platform. They also apply to how you use the interactive demo and
        communicate with us.
      </p>

      <h2>Core rules</h2>
      <p>Do not create, upload, request or promote content that:</p>
      <ul>
        <li>
          is illegal or facilitates illegal activity, including fraud, scams,
          malware or the sale of regulated goods;
        </li>
        <li>
          involves the sexual exploitation or abuse of minors, or any sexual
          content involving minors;
        </li>
        <li>
          is sexually explicit, pornographic or non-consensual, including
          sexualized deepfakes or intimate imagery of real people;
        </li>
        <li>
          promotes violence, terrorism, self-harm or eating disorders, or
          threatens or harasses other people;
        </li>
        <li>
          contains hate speech or discriminates against people based on
          protected characteristics;
        </li>
        <li>
          impersonates a real person, brand or public figure in a deceptive way
          or spreads intentionally false information;
        </li>
        <li>
          infringes copyright, trademark, music, voice, image or other
          intellectual property or privacy rights;
        </li>
        <li>
          violates the terms, community guidelines or monetization rules of
          TikTok Live, YouTube Live or any other platform where you stream.
        </li>
      </ul>

      <h2>AI character transparency</h2>
      <ul>
        <li>
          Make it clear to viewers that the performer is an AI character where
          required by the platform or by applicable law.
        </li>
        <li>
          Do not present an AI character as a real human in contexts where that
          could mislead viewers, especially about identity, credentials or
          endorsements.
        </li>
        <li>
          Use only photos, voice samples, likenesses and personal data that you
          own or have permission to use.
        </li>
      </ul>

      <h2>Rights and permissions</h2>
      <p>
        You are responsible for making sure you have the rights to every asset
        used with your character, including the base model, textures, animation
        clips, music, sounds and text. If a character is based on a real person,
        you need that person&apos;s consent before publishing or monetizing the
        stream.
      </p>

      <h2>Moderation and enforcement</h2>
      <p>
        We may review reported content and restrict, remove or refuse content,
        characters or streams that break these guidelines or the rules of the
        platforms they use. Serious or repeated violations may result in
        suspension from Donaraid features, including early access, without
        notice where necessary for safety.
      </p>

      <h2>Reporting a problem</h2>
      <p>
        If you see a Donaraid-powered stream or character that you believe
        breaks these guidelines, email{' '}
        <a href="mailto:support@donadroid.cc">support@donadroid.cc</a> with the
        platform, streamer name or URL, a short description and any relevant
        screenshots. Reports are reviewed by{' '}
        <a href={AUTHOR_PATH}>{AUTHOR_NAME}</a>.
      </p>

      <h2>Updates</h2>
      <p>
        These guidelines may be updated as Donaraid launches new features and as
        platform rules evolve. The latest version is always published on this
        page.
      </p>
    </InfoPage>
  );
}
