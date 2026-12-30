'use client';

import { OverviewCharactersSection } from './OverviewCharactersSection';
import { OverviewGenerationsSection } from './OverviewGenerationsSection';
import { OverviewHeader } from './OverviewHeader';
import { OverviewHelpCard } from './OverviewHelpCard';
import { OverviewLiveBanner } from './OverviewLiveBanner';
import { OverviewLiveCard } from './OverviewLiveCard';
import { OverviewQuickActions } from './OverviewQuickActions';
import { OverviewStats } from './OverviewStats';
import { OverviewWalletCard } from './OverviewWalletCard';

export function OverviewView() {
  return (
    <div>
      <OverviewHeader />
      <OverviewLiveBanner />
      <OverviewHelpCard />
      <OverviewStats />
      <div className="mt-6 grid gap-6 xl:grid-cols-[minmax(0,1.35fr)_minmax(0,0.65fr)]">
        <div className="flex flex-col gap-6">
          <OverviewCharactersSection />
          <OverviewGenerationsSection />
        </div>
        <div className="flex flex-col gap-6">
          <OverviewLiveCard />
          <OverviewWalletCard />
          <OverviewQuickActions />
        </div>
      </div>
    </div>
  );
}
