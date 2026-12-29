import type { FaqEntry } from '../../data/faq';
import { PixelIcon } from '../../ui/PixelIcon';

interface FaqItemProps {
  readonly entry: FaqEntry;
  readonly defaultOpen?: boolean;
}

/** One accordion row; native <details name="faq"> keeps only one item open. */
export function FaqItem({ entry, defaultOpen = false }: FaqItemProps) {
  return (
    <details
      name="faq"
      className="group border-2 border-ink bg-white shadow-[4px_4px_0_0_#0b1324]"
      open={defaultOpen}
    >
      <summary className="flex cursor-pointer list-none items-center justify-between gap-5 p-5 text-[16px] leading-snug font-extrabold text-ink sm:p-6 sm:text-[17px] [&::-webkit-details-marker]:hidden">
        <span>{entry.question}</span>
        <span
          className="flex h-7 w-7 flex-none items-center justify-center border-2 border-ink bg-mist transition-transform duration-150 group-open:rotate-45 group-open:bg-coin"
          aria-hidden="true"
        >
          <PixelIcon
            name="plus"
            size={13}
            palette={{ k: '#0b1324', m: '#0b1324' }}
          />
        </span>
      </summary>
      <div className="px-5 pb-5 sm:px-6 sm:pb-6">
        <p className="border-t-2 border-dashed border-ink/10 pt-4 text-[15px] leading-[1.75] text-ink/70">
          {entry.answer}
        </p>
      </div>
    </details>
  );
}
