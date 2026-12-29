'use client';

import { useMemo, useState, type CSSProperties } from 'react';
import { cx } from '@/shared/lib/cx';
import { formatNumber, formatUsd } from '@/shared/lib/format';
import {
  PRICING,
  estimateMonthlyCost,
  sliderFillPercentage,
} from '../../data/pricing';

/** Interactive pay-as-you-go estimate: hours per week → monthly airtime cost. */
export function CostCalculator() {
  const [hours, setHours] = useState<number>(PRICING.defaultHoursPerWeek);
  const { monthlyMinutes, monthlyCost } = useMemo(
    () => estimateMonthlyCost(hours),
    [hours],
  );

  return (
    <div className="flex h-full flex-col border-2 border-white/15 bg-[#0f1b33] p-6 sm:p-8">
      <p className="font-pixel text-[10px] leading-none tracking-[0.08em] text-mint">
        COST CALCULATOR
      </p>
      <h3 className="mt-4 text-[24px] leading-tight font-extrabold tracking-[-0.02em] text-white">
        What would a month cost?
      </h3>

      <div className="mt-8 flex items-end justify-between gap-4">
        <label
          htmlFor="hours-live"
          className="text-[14px] font-bold text-white/75"
        >
          Hours live per week
        </label>
        <span className="font-pixel text-[22px] leading-none text-white">
          {hours}
          <span className="ml-1.5 font-sans text-[14px] font-bold text-white/50">
            h
          </span>
        </span>
      </div>

      <input
        id="hours-live"
        type="range"
        min={PRICING.minHoursPerWeek}
        max={PRICING.maxHoursPerWeek}
        step={1}
        value={hours}
        onChange={(event) => setHours(Number(event.target.value))}
        className="cost-slider mt-5"
        style={
          {
            '--fill': `${sliderFillPercentage(hours)}%`,
          } as CSSProperties
        }
        aria-valuetext={`${hours} hours per week`}
      />

      <div className="mt-4 flex flex-wrap gap-2">
        {PRICING.presets.map((preset) => (
          <button
            key={preset.label}
            type="button"
            className={cx('preset-chip', hours === preset.hours && 'is-active')}
            aria-pressed={hours === preset.hours}
            onClick={() => setHours(preset.hours)}
          >
            {preset.label} · {preset.hours}h
          </button>
        ))}
      </div>

      <div className="mt-8 border-2 border-white/15 bg-[#0a1326] p-5">
        <p className="font-pixel text-[8px] leading-[1.5] tracking-[0.08em] text-white/55">
          ESTIMATED MONTHLY COST
        </p>
        <div className="mt-4 flex flex-wrap items-baseline gap-x-3 gap-y-2">
          <span className="text-gradient-bright font-pixel text-[clamp(2rem,4.2vw,3rem)] leading-none">
            {formatUsd(monthlyCost)}
          </span>
          <span className="text-[14px] font-bold text-white/50">
            ~{formatNumber(monthlyMinutes)} live minutes / month
          </span>
        </div>

        <dl className="mt-6 grid grid-cols-3 gap-3 border-t-2 border-dashed border-white/10 pt-4">
          <div>
            <dt className="font-pixel text-[7px] leading-none text-white/55">
              RATE
            </dt>
            <dd className="mt-2.5 text-[14px] font-extrabold text-white">
              ${PRICING.ratePerMinute.toFixed(2)}/min
            </dd>
          </div>
          <div>
            <dt className="font-pixel text-[7px] leading-none text-white/55">
              MONTHLY FEE
            </dt>
            <dd className="mt-2.5 text-[14px] font-extrabold text-mint">$0</dd>
          </div>
          <div>
            <dt className="font-pixel text-[7px] leading-none text-white/55">
              FREE MINUTES
            </dt>
            <dd className="mt-2.5 text-[14px] font-extrabold text-white">
              {PRICING.freeMinutes}
            </dd>
          </div>
        </dl>
      </div>

      <p className="mt-5 text-[12.5px] leading-relaxed text-white/50">
        Estimate only — you pay for the seconds you actually stream. Gift
        revenue is paid out to you by TikTok and YouTube, not by Donaraid.
      </p>
    </div>
  );
}
