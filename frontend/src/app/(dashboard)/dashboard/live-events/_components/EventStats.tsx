import { memo } from 'react';
import { useLiveEventStats } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

function EventStatsInner() {
  const { total, played, ignored, failed, queued } = useLiveEventStats();
  const stats = [
    {
      label: 'Total events',
      value: total,
      hint: `${queued} in queue now`,
      icon: 'events' as const,
      bg: 'bg-white',
    },
    {
      label: 'Played',
      value: played,
      hint: 'Finished on the overlay',
      icon: 'check' as const,
      bg: 'bg-mint',
    },
    {
      label: 'Ignored',
      value: ignored,
      hint: 'No trigger or on cooldown',
      icon: 'close' as const,
      bg: 'bg-coin',
    },
    {
      label: 'Failed',
      value: failed,
      hint: 'Dropped before playback',
      icon: 'spark' as const,
      bg: 'bg-white',
    },
  ];
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {stats.map((stat) => (
        <div key={stat.label} className="dash-card dash-stat-strip p-4">
          <div className="flex items-center justify-between gap-2">
            <span className="font-pixel text-[8px] tracking-[0.08em] text-ink/65 uppercase">
              {stat.label}
            </span>
            <span
              className={`flex h-8 w-8 items-center justify-center border-2 border-ink ${stat.bg}`}
            >
              <DashIcon name={stat.icon} size={16} />
            </span>
          </div>
          <p className="mt-4 text-[32px] leading-none font-extrabold text-ink">
            {stat.value}
          </p>
          <p className="mt-2 text-[12px] font-semibold text-ink/60">
            {stat.hint}
          </p>
        </div>
      ))}
    </div>
  );
}

export const EventStats = memo(EventStatsInner);
