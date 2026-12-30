'use client';

import Link from 'next/link';
import { useCharacters, useGenerationSummary } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

const ACTIONS = [
  { href: '/dashboard/characters/new', label: 'Generate a 3D character' },
  { href: '/dashboard/animations', label: 'Generate an animation' },
  { href: '/dashboard/collections', label: 'Organize a collection' },
  { href: '/dashboard/live', label: 'Open live studio' },
  { href: '/dashboard/triggers', label: 'Manage live triggers' },
];

export function OverviewQuickActions() {
  const { active, activeCharacterId } = useGenerationSummary();
  const characters = useCharacters();
  const targetName = characters.find(
    (item) => item.id === activeCharacterId,
  )?.name;
  return (
    <section className="dash-card p-5">
      <h2 className="text-[18px] font-extrabold text-ink">Quick actions</h2>
      <div className="mt-4 flex flex-col gap-2.5">
        {ACTIONS.map((action) => (
          <Link
            key={action.href}
            href={action.href}
            className="flex items-center justify-between gap-3 border-2 border-ink bg-mist px-3 py-2.5 text-[13px] font-extrabold text-ink transition-transform hover:-translate-y-0.5"
          >
            {action.label}
            <DashIcon name="arrow-right" size={15} />
          </Link>
        ))}
      </div>
      {active > 0 ? (
        <p className="mt-4 flex items-center gap-2 border-t-2 border-dashed border-ink/10 pt-3 text-[12px] font-semibold text-ink/60">
          <DashIcon name="spark" size={14} />
          {active} job
          {active === 1 ? '' : 's'} in progress.
          {targetName ? ` Target: ${targetName}.` : ''}
        </p>
      ) : null}
    </section>
  );
}
