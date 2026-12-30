import type { Metadata } from 'next';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  AUTHOR_ROLE,
  OG_IMAGE,
  SITE_DESCRIPTION,
  buildFaqPageJsonLd,
  serializeJsonLd,
  SITE_NAME,
  SITE_TITLE,
  SITE_PUBLISHED_DATE,
  SITE_TWITTER_HANDLE,
  SITE_UPDATED_DATE,
  SOCIAL_DESCRIPTION,
  SOCIAL_PROFILES,
  SUPPORT_EMAIL,
  buildAbsoluteUrl,
  getSiteUrl,
} from '@/shared/lib/site';
import { FAQS } from './_components/data/faq';
import { BottomRobot } from './_components/layout/BottomRobot';
import { Footer } from './_components/layout/Footer';
import { Header } from './_components/layout/Header';
import { ScrollPaintRobot } from './_components/layout/ScrollPaintRobot';
import { Characters } from './_components/sections/Characters';
import { Faq } from './_components/sections/Faq';
import { Features } from './_components/sections/Features';
import { FinalCta } from './_components/sections/FinalCta';
import { Hero } from './_components/sections/Hero';
import { HowItWorks } from './_components/sections/HowItWorks';
import { LiveDemo } from './_components/sections/LiveDemo';
import { Pricing } from './_components/sections/Pricing';
import { RelatedReading } from './_components/sections/RelatedReading';
import { Ticker } from './_components/sections/Ticker';
import { PixelTrail } from './_components/ui/PixelTrail';

export function generateMetadata(): Metadata {
  const siteUrl = getSiteUrl();
  const canonical = buildAbsoluteUrl(siteUrl, '/');
  const image = {
    ...OG_IMAGE,
    url: buildAbsoluteUrl(siteUrl, OG_IMAGE.url),
  };

  return {
    alternates: { canonical },
    openGraph: {
      type: 'website',
      locale: 'en_US',
      siteName: SITE_NAME,
      url: canonical,
      title: SITE_TITLE,
      description: SOCIAL_DESCRIPTION,
      images: [image],
    },
    twitter: {
      card: 'summary_large_image',
      title: SITE_TITLE,
      description: SOCIAL_DESCRIPTION,
      images: [image.url],
      ...(SITE_TWITTER_HANDLE
        ? { site: SITE_TWITTER_HANDLE, creator: SITE_TWITTER_HANDLE }
        : {}),
    },
  };
}

export default function HomePage() {
  const siteUrl = getSiteUrl();
  const siteRoot = buildAbsoluteUrl(siteUrl, '/');
  const authorUrl = buildAbsoluteUrl(siteUrl, AUTHOR_PATH);
  const organizationId = buildAbsoluteUrl(siteUrl, '/#organization');
  const socialProfiles = SOCIAL_PROFILES.flatMap((profile) =>
    profile.href ? [profile.href] : [],
  );
  const jsonLd = [
    {
      '@context': 'https://schema.org',
      '@type': 'Organization',
      '@id': organizationId,
      name: SITE_NAME,
      url: siteRoot,
      logo: buildAbsoluteUrl(siteUrl, '/icons/icon-512.png'),
      email: SUPPORT_EMAIL,
      founder: {
        '@type': 'Person',
        name: AUTHOR_NAME,
        url: authorUrl,
        jobTitle: AUTHOR_ROLE,
      },
      contactPoint: {
        '@type': 'ContactPoint',
        contactType: 'customer support',
        email: SUPPORT_EMAIL,
      },
      ...(socialProfiles.length > 0 ? { sameAs: socialProfiles } : {}),
    },
    {
      '@context': 'https://schema.org',
      '@type': 'WebSite',
      name: SITE_NAME,
      url: siteRoot,
      description: SITE_DESCRIPTION,
      inLanguage: 'en',
      publisher: { '@id': organizationId },
    },
    {
      '@context': 'https://schema.org',
      '@type': 'SoftwareApplication',
      name: SITE_NAME,
      applicationCategory: 'EntertainmentApplication',
      operatingSystem: 'Web',
      url: siteRoot,
      description: SITE_DESCRIPTION,
      datePublished: SITE_PUBLISHED_DATE,
      dateModified: SITE_UPDATED_DATE,
      author: {
        '@type': 'Person',
        name: AUTHOR_NAME,
        url: authorUrl,
      },
      publisher: { '@id': organizationId },
    },
    buildFaqPageJsonLd(FAQS),
  ];

  return (
    <div
      id="top"
      tabIndex={-1}
      className="relative flex min-h-svh flex-col overflow-x-clip bg-paper outline-none"
    >
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: serializeJsonLd(jsonLd) }}
      />
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <Header />
      <main id="main-content" tabIndex={-1} className="flex-1 outline-none">
        <Hero />
        <Ticker />
        <LiveDemo />
        <HowItWorks />
        <Characters />
        <Features />
        <Pricing />
        <Faq />
        <RelatedReading />
        <Ticker reverse />
        <FinalCta />
      </main>
      <Footer />
      <ScrollPaintRobot />
      <BottomRobot />
      <PixelTrail />
    </div>
  );
}
