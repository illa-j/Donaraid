import { Footer } from '../layout/Footer';
import { Header } from '../layout/Header';
import { BoltFigure } from '../three/BoltFigure';
import { PixelIcon } from '../ui/PixelIcon';
import { AuthPanel } from './AuthPanel';
import './auth.css';

type AuthMode = 'sign-in' | 'sign-up';

interface AuthScreenProps {
  readonly mode: AuthMode;
}

const COPY: Record<
  AuthMode,
  {
    readonly eyebrow: string;
    readonly title: string;
    readonly description: string;
    readonly perks: readonly string[];
  }
> = {
  'sign-in': {
    eyebrow: 'Account · Sign in',
    title: 'WELCOME BACK, CREATOR.',
    description:
      'Sign in to manage your 3D characters, live streams and wallet balance. One tap with Telegram or Google — no passwords to remember.',
    perks: [
      'Pick up where you left off',
      'Manage characters and animations',
      'Track your wallet and live minutes',
    ],
  },
  'sign-up': {
    eyebrow: 'Account · Sign up',
    title: 'GO LIVE IN A FEW TAPS.',
    description:
      'Create your Donaraid account with Telegram or Google. No long forms and no passwords — pick a provider and you are in.',
    perks: [
      '60 free minutes at launch',
      'Pay as you go — no subscription',
      'Characters, streams and wallet in one place',
    ],
  },
};

/** Shared split-screen shell for the Telegram / Google auth pages. */
export function AuthScreen({ mode }: AuthScreenProps) {
  const copy = COPY[mode];

  return (
    <div
      id="top"
      tabIndex={-1}
      className="relative flex min-h-svh flex-col overflow-x-clip bg-paper outline-none"
    >
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <Header home={false} />

      <main
        id="main-content"
        tabIndex={-1}
        className="flex-1 outline-none pt-[72px]"
      >
        <section className="auth-page relative overflow-hidden py-10 md:py-16">
          <div className="auth-page__grid" aria-hidden="true" />

          <div className="container-x relative z-10">
            <div className="mx-auto grid max-w-[1040px] overflow-hidden border-2 border-ink bg-white shadow-[8px_8px_0_0_#3ef2c8] lg:grid-cols-[1.06fr_0.94fr]">
              <div className="p-6 sm:p-10 lg:p-12">
                <p className="font-pixel text-[9px] leading-none tracking-[0.14em] text-ink/60 uppercase">
                  {copy.eyebrow}
                </p>
                <h1 className="mt-5 font-pixel text-[clamp(1.3rem,3vw,2rem)] leading-[1.38] text-ink">
                  {copy.title}
                </h1>
                <p className="mt-4 max-w-[460px] text-[15px] leading-[1.75] text-ink/70">
                  {copy.description}
                </p>

                <div className="mt-8">
                  <AuthPanel mode={mode} />
                </div>
              </div>

              <aside className="auth-showcase on-dark relative flex min-h-[390px] flex-col justify-between overflow-hidden p-6 text-white sm:p-8 lg:p-10">
                <div className="auth-showcase__grid" aria-hidden="true" />

                <h2 className="sr-only">
                  {mode === 'sign-up'
                    ? 'Why create a Donaraid account'
                    : 'Why sign in to Donaraid'}
                </h2>

                <div className="relative z-10 flex items-center justify-between gap-3">
                  <span className="border border-white/20 bg-white/5 px-2.5 py-1.5 font-pixel text-[8px] leading-none tracking-[0.08em] text-mint uppercase">
                    Donaraid account
                  </span>
                  <span className="flex items-center gap-2 font-pixel text-[7px] leading-none tracking-[0.08em] text-white/55 uppercase">
                    <span className="h-1.5 w-1.5 bg-mint" aria-hidden="true" />
                    Secure OAuth
                  </span>
                </div>

                <div className="relative z-10 flex flex-1 items-center justify-center py-6">
                  <BoltFigure
                    variant="compact"
                    greet
                    tilt={false}
                    clickClips={['wave', 'cheer']}
                    bootDelayMs={500}
                    className="h-[196px] w-[196px]"
                    ariaLabel="Bolt, the 3D Donaraid robot — click to say hi"
                  />
                </div>

                <ul className="relative z-10 grid list-none gap-3 border-t-2 border-white/10 pt-5 text-[14px] leading-snug font-semibold text-white/70">
                  {copy.perks.map((perk) => (
                    <li key={perk} className="flex items-center gap-2.5">
                      <PixelIcon name="check" size={12} />
                      {perk}
                    </li>
                  ))}
                </ul>
              </aside>
            </div>
          </div>
        </section>
      </main>

      <Footer home={false} />
    </div>
  );
}
