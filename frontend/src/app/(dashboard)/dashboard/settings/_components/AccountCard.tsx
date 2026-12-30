import { formatDate } from '../../../_lib/format';

export function AccountCard({ createdAt }: { readonly createdAt: string }) {
  return (
    <section className="dash-card p-5 sm:p-6">
      <h2 className="text-[18px] font-extrabold text-ink">Account</h2>
      <dl className="mt-4 grid gap-3 text-[13px]">
        <div className="flex items-center justify-between gap-3 border-b border-ink/10 pb-3">
          <dt className="font-bold text-ink/65">Member since</dt>
          <dd className="font-extrabold text-ink">{formatDate(createdAt)}</dd>
        </div>
        <div className="flex items-center justify-between gap-3 border-b border-ink/10 pb-3">
          <dt className="font-bold text-ink/65">Plan</dt>
          <dd className="font-extrabold text-ink">Pay as you go</dd>
        </div>
        <div className="flex items-center justify-between gap-3">
          <dt className="font-bold text-ink/65">Subscription</dt>
          <dd className="font-extrabold text-ink">None</dd>
        </div>
      </dl>
    </section>
  );
}
