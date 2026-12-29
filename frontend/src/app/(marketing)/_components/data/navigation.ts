export interface NavigationItem {
  readonly id: string;
  readonly href: string;
  readonly label: string;
}

export const PRIMARY_NAVIGATION: readonly NavigationItem[] = [
  { id: 'demo', href: '#demo', label: 'Live demo' },
  { id: 'how', href: '#how', label: 'How it works' },
  { id: 'characters', href: '#characters', label: 'Characters' },
  { id: 'features', href: '#features', label: 'Features' },
  { id: 'pricing', href: '#pricing', label: 'Pricing' },
  { id: 'faq', href: '#faq', label: 'FAQ' },
] as const;

export const SECTION_IDS = {
  top: 'top',
  demo: 'demo',
  how: 'how',
  characters: 'characters',
  features: 'features',
  pricing: 'pricing',
  faq: 'faq',
  earlyAccess: 'early-access',
} as const;

export interface FooterLink {
  readonly label: string;
  readonly href: string;
}

export interface FooterColumn {
  readonly title: string;
  readonly links: readonly FooterLink[];
}

export const FOOTER_COLUMNS: readonly FooterColumn[] = [
  {
    title: 'Product',
    links: [
      { label: 'Live demo', href: '#demo' },
      { label: 'How it works', href: '#how' },
      { label: 'Features', href: '#features' },
      { label: 'Pricing', href: '#pricing' },
      { label: 'FAQ', href: '#faq' },
    ],
  },
  {
    title: 'Get started',
    links: [
      { label: 'Sign in', href: '/sign-in' },
      { label: 'Sign up', href: '/sign-up' },
      { label: 'Get early access', href: '#early-access' },
      { label: 'Cost calculator', href: '#pricing' },
      { label: 'Send a gift to the robot', href: '#demo' },
      { label: 'Contact support', href: '/contact' },
    ],
  },
  {
    title: 'Company',
    links: [
      { label: 'About Donaraid', href: '/about' },
      { label: 'Author: illa-j', href: '/author/illa-j' },
      { label: 'Editorial policy', href: '/editorial-policy' },
    ],
  },
  {
    title: 'Legal',
    links: [
      { label: 'Privacy Policy', href: '/privacy' },
      { label: 'Terms of Service', href: '/terms' },
      { label: 'Content Guidelines', href: '/content-guidelines' },
    ],
  },
] as const;

export const PLATFORMS = ['TikTok Live', 'YouTube Live'] as const;
