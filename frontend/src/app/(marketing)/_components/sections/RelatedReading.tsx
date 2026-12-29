interface RelatedLink {
  readonly href: string;
  readonly kicker: string;
  readonly title: string;
  readonly description: string;
  readonly anchor: string;
}

const RELATED_LINKS: readonly RelatedLink[] = [
  {
    href: '/about',
    kicker: 'Company',
    title: 'About Donaraid',
    description:
      'What Donaraid is, how the 3D AI live-streamer works and the principles behind the product.',
    anchor: 'Read about Donaraid',
  },
  {
    href: '/author/illa-j',
    kicker: 'Author',
    title: 'Meet illa-j',
    description:
      'The founder and sole developer designing, building and maintaining Donaraid.',
    anchor: 'Read the illa-j profile',
  },
  {
    href: '/editorial-policy',
    kicker: 'Standards',
    title: 'Editorial policy',
    description:
      'How Donaraid creates, reviews, corrects and updates the content published on this site.',
    anchor: 'Read the editorial policy',
  },
  {
    href: '/contact',
    kicker: 'Support',
    title: 'Contact Donaraid',
    description:
      'Email support for product questions, early-access issues, bug reports and privacy requests.',
    anchor: 'Contact Donaraid support',
  },
  {
    href: '/privacy',
    kicker: 'Privacy',
    title: 'Privacy Policy',
    description:
      'How waitlist emails, support messages, local storage and technical data are handled.',
    anchor: 'Read the privacy policy',
  },
  {
    href: '/terms',
    kicker: 'Legal',
    title: 'Terms of Service',
    description:
      'The terms that apply to this pre-launch website, the waitlist and the interactive demo.',
    anchor: 'Read the terms of service',
  },
  {
    href: '/content-guidelines',
    kicker: 'Safety',
    title: 'Content guidelines',
    description:
      'The rules for AI characters, livestreams, gift animations, chat interactions and uploaded assets.',
    anchor: 'Read the content guidelines',
  },
];

/** Descriptive internal links to the company, author, support and policy pages. */
export function RelatedReading() {
  return (
    <section
      id="explore"
      aria-labelledby="explore-heading"
      tabIndex={-1}
      className="relative border-t-2 border-ink bg-mist py-16 outline-none md:py-20"
    >
      <div className="container-x">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between md:gap-10">
          <div>
            <p className="font-pixel text-[9px] leading-none tracking-[0.14em] text-ink/60 uppercase">
              Explore
            </p>
            <h2
              id="explore-heading"
              className="mt-3 font-pixel text-[clamp(1.1rem,2.4vw,1.65rem)] leading-[1.4] text-ink"
            >
              EXPLORE <span className="text-gradient">DONARAID.</span>
            </h2>
          </div>
          <p className="max-w-[460px] text-[14px] leading-relaxed font-semibold text-ink/65">
            More about the project, its author, editorial standards, support and
            the rules that keep AI live streams safe.
          </p>
        </div>

        <ul className="mt-8 grid list-none gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {RELATED_LINKS.map((link) => (
            <li key={link.href} className="h-full">
              <a
                href={link.href}
                className="group flex h-full flex-col justify-between gap-5 border-2 border-ink bg-white p-5 shadow-[4px_4px_0_0_#0b1324] transition-transform duration-150 hover:-translate-x-[2px] hover:-translate-y-[2px] focus-visible:-translate-x-[2px] focus-visible:-translate-y-[2px] focus-visible:outline-3 focus-visible:outline-offset-3 focus-visible:outline-[#1d4ed8]"
              >
                <div>
                  <span className="font-pixel text-[8px] leading-none tracking-[0.08em] text-ink/60 uppercase">
                    {link.kicker}
                  </span>
                  <h3 className="mt-3 text-[18px] leading-tight font-extrabold text-ink">
                    {link.title}
                  </h3>
                  <p className="mt-2 text-[14px] leading-relaxed text-ink/65">
                    {link.description}
                  </p>
                </div>
                <span className="inline-flex items-center gap-2 text-[12px] leading-snug font-extrabold tracking-[0.03em] text-ink underline decoration-2 underline-offset-4 group-hover:text-[#1d4ed8]">
                  {link.anchor}
                  <span aria-hidden="true">→</span>
                </span>
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
