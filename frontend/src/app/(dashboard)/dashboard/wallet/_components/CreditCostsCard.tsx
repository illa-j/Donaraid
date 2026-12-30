'use client';

import { formatNumber } from '../../../_lib/format';
import { useGenerationOptionsQuery } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

export function CreditCostsCard() {
  const query = useGenerationOptionsQuery();
  const options = query.data;

  return (
    <section className="dash-card min-w-0 p-5 sm:p-6">
      <h2 className="text-[18px] font-extrabold text-ink">
        What credits are used for
      </h2>
      {query.isPending ? (
        <p className="mt-4 text-[13px] font-semibold text-ink/60">
          Loading generation prices…
        </p>
      ) : query.isError || !options ? (
        <p
          role="alert"
          className="mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          Could not load generation prices.
        </p>
      ) : (
        <>
          <ul className="mt-4 flex list-none flex-col gap-3">
            {options.character_providers.map((provider) => (
              <li
                key={provider.id}
                className="flex flex-wrap items-start justify-between gap-3 border-2 border-ink/15 bg-mist px-3 py-2.5"
              >
                <span className="flex min-w-0 flex-1 items-start gap-2">
                  <DashIcon name="characters" size={17} className="mt-0.5" />
                  <span className="min-w-0">
                    <span className="block text-[14px] font-extrabold text-ink">
                      {provider.label}
                    </span>
                    {provider.description ? (
                      <span className="mt-0.5 block text-[12px] leading-relaxed text-ink/65">
                        {provider.description}
                      </span>
                    ) : null}
                  </span>
                </span>
                <span className="text-[13px] font-extrabold whitespace-nowrap text-ink">
                  {formatNumber(provider.cost_credits)} credits
                </span>
              </li>
            ))}
            <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-2 border-ink/15 bg-mist px-3 py-2.5">
              <span className="flex min-w-0 items-center gap-2 text-[14px] font-extrabold text-ink">
                <DashIcon name="animations" size={17} />
                Animation generation
              </span>
              <span className="text-[13px] font-extrabold whitespace-nowrap text-ink">
                {formatNumber(options.animation_cost_credits)} credits
              </span>
            </li>
          </ul>
          <p className="mt-4 text-[12px] leading-relaxed text-ink/65">
            Prices come from the current backend configuration. Credits are
            charged when a generation starts and automatically refunded when it
            fails, times out or is cancelled.
          </p>
        </>
      )}
    </section>
  );
}
