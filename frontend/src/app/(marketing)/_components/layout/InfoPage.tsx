import Link from 'next/link';
import type { ReactNode } from 'react';
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  SITE_UPDATED_LABEL,
  SUPPORT_EMAIL,
  buildBreadcrumbJsonLd,
  getSiteUrl,
  serializeJsonLd,
} from '@/shared/lib/site';
import { Footer } from './Footer';
import { Header } from './Header';
import './info-page.css';

interface InfoPageProps {
  readonly eyebrow: string;
  readonly title: string;
  readonly description: string;
  readonly children: ReactNode;
  readonly path?: string;
  readonly jsonLd?: Record<string, unknown>;
}

/**
 * Shared shell for secondary marketing pages (about, author, policies, contact).
 * Uses the same header/footer as the landing page with cross-page anchor links.
 */
export function InfoPage({
  eyebrow,
  title,
  description,
  children,
  path,
  jsonLd,
}: InfoPageProps) {
  const structuredData = [
    ...(jsonLd ? [jsonLd] : []),
    ...(path
      ? [
          buildBreadcrumbJsonLd(getSiteUrl(), [
            { name: 'Home', path: '/' },
            { name: title, path },
          ]),
        ]
      : []),
  ];
  return (
    <div
      id="top"
      tabIndex={-1}
      className="relative flex min-h-svh flex-col overflow-x-clip bg-paper outline-none"
    >
      {structuredData.length > 0 ? (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: serializeJsonLd(structuredData),
          }}
        />
      ) : null}
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <Header home={false} />
      <main
        id="main-content"
        tabIndex={-1}
        className="flex-1 outline-none pt-[72px]"
      >
        <section className="info-hero relative overflow-hidden border-b-2 border-ink py-14 text-white md:py-20">
          <div className="info-hero__grid" aria-hidden="true" />
          <div className="container-x relative z-10">
            <p className="font-pixel text-[9px] leading-none tracking-[0.14em] text-mint uppercase">
              {eyebrow}
            </p>
            <h1 className="mt-5 max-w-[900px] font-pixel text-[clamp(1.35rem,3.4vw,2.4rem)] leading-[1.38] text-white">
              {title}
            </h1>
            <p className="mt-5 max-w-[680px] text-[16px] leading-[1.8] text-white/70 md:text-[17px]">
              {description}
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-x-3 gap-y-2 font-pixel text-[8px] leading-none tracking-[0.08em] text-white/60 uppercase">
              <span>
                By{' '}
                <a
                  href={AUTHOR_PATH}
                  className="text-mint underline decoration-mint/40 underline-offset-4 transition-colors hover:text-white"
                >
                  {AUTHOR_NAME}
                </a>
              </span>
              <span aria-hidden="true">·</span>
              <span>Updated {SITE_UPDATED_LABEL}</span>
            </div>
          </div>
        </section>

        <section className="bg-paper py-14 md:py-20">
          <div className="container-x max-w-[860px]">
            <article className="info-prose">{children}</article>

            <div className="mt-12 flex flex-col gap-4 border-t-2 border-dashed border-ink/10 pt-6 sm:flex-row sm:items-center sm:justify-between">
              <Link
                href="/"
                className="inline-flex items-center gap-2 text-[13px] font-extrabold tracking-[0.04em] text-ink underline decoration-2 underline-offset-4 hover:text-[#1d4ed8]"
              >
                <span aria-hidden="true">←</span> Back to Donaraid
              </Link>
              <a
                href={`mailto:${SUPPORT_EMAIL}`}
                className="text-[13px] font-bold text-ink/65 underline decoration-ink/25 underline-offset-4 transition-colors hover:text-ink"
              >
                Questions? Email {SUPPORT_EMAIL}
              </a>
            </div>
          </div>
        </section>
      </main>
      <Footer home={false} />
    </div>
  );
}
