import { FooterBrand } from './footer/FooterBrand';
import { FooterLegal } from './footer/FooterLegal';
import { FooterNavigation } from './footer/FooterNavigation';

interface FooterProps {
  readonly home?: boolean;
}

export function Footer({ home = true }: FooterProps) {
  const base = home ? '' : '/';
  return (
    <footer
      id="site-footer"
      className="border-t-2 border-ink bg-[#070d1a] pt-14 pb-8 text-white"
    >
      <div className="container-x">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-8">
          <FooterBrand home={home} />
          <FooterNavigation base={base} />
        </div>
        <FooterLegal />
      </div>
    </footer>
  );
}
