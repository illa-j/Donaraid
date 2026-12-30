import { FOOTER_COLUMNS } from '../../data/navigation';

interface FooterNavigationProps {
  readonly base?: string;
}

export function FooterNavigation({ base = '' }: FooterNavigationProps) {
  return (
    <div className="grid gap-10 sm:grid-cols-2 lg:col-span-8 lg:grid-cols-4">
      {FOOTER_COLUMNS.map((column) => (
        <nav key={column.title} aria-label={column.title}>
          <h2 className="font-pixel text-[9px] tracking-[0.1em] text-mint uppercase">
            {column.title}
          </h2>
          <ul className="mt-5 flex flex-col gap-3">
            {column.links.map((link) => (
              <li key={link.label}>
                <a
                  href={
                    link.href.startsWith('#')
                      ? `${base}${link.href}`
                      : link.href
                  }
                  className="text-[14px] font-medium text-white/65 transition-colors hover:text-white"
                >
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      ))}
    </div>
  );
}
