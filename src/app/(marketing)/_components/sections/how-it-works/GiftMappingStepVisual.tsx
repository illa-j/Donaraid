import type { IconName } from '../../ui/pixel-icons';
import { PixelIcon } from '../../ui/PixelIcon';

interface MappingRow {
  readonly icon: IconName;
  readonly from: string;
  readonly to: string;
  readonly tint: string;
}

const MAPPING_ROWS: readonly MappingRow[] = [
  { icon: 'rose', from: 'ROSE', to: 'WINK', tint: '#ffe3ec' },
  { icon: 'guitar', from: 'GUITAR', to: 'RIFF SOLO', tint: '#ede9fe' },
  { icon: 'rocket', from: 'ROCKET', to: 'BLAST-OFF', tint: '#ffedd5' },
] as const;

export function GiftMappingStepVisual() {
  return (
    <div className="flex h-full flex-col justify-center gap-2.5">
      {MAPPING_ROWS.map((row) => (
        <div
          key={row.from}
          className="flex items-center gap-2.5 border-2 border-ink bg-white px-2.5 py-2 shadow-[2px_2px_0_#0b1324]"
        >
          <PixelIcon name={row.icon} size={18} />
          <span className="font-pixel text-[8px] text-ink">{row.from}</span>
          <span
            className="mx-1 h-0 flex-1 border-t-2 border-dashed border-ink/25"
            aria-hidden="true"
          />
          <span
            className="border-2 border-ink px-2 py-1 font-pixel text-[7px] leading-none text-ink"
            style={{ backgroundColor: row.tint }}
          >
            {row.to}
          </span>
        </div>
      ))}
    </div>
  );
}
