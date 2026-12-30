import Link from 'next/link';

export function AnimationFormFeedback({
  error,
  notice,
}: {
  readonly error: string | null;
  readonly notice: string | null;
}) {
  return (
    <>
      {error ? (
        <p
          role="alert"
          className="mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}{' '}
          {error.toLowerCase().includes('not enough credits') ? (
            <Link href="/dashboard/wallet" className="underline">
              Top up credits
            </Link>
          ) : null}
        </p>
      ) : null}
      {notice ? (
        <p
          role="status"
          className="mt-3 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]"
        >
          {notice}{' '}
          <Link href="/dashboard/generations" className="underline">
            Open generations
          </Link>
        </p>
      ) : null}
    </>
  );
}
