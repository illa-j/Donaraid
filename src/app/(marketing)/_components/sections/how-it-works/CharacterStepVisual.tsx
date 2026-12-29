import { BoltFallback } from '../../three/BoltFallback';

const CHARACTER_ROWS = [
  ['NAME', 'BOLT'],
  ['VOICE', 'CHILL'],
  ['VIBE', 'CHAOTIC'],
] as const;

const PALETTE_SWATCHES = [
  '#3ef2c8',
  '#22d3ee',
  '#3b82f6',
  '#ffd23f',
  '#ff5c8a',
] as const;

export function CharacterStepVisual() {
  return (
    <div className="flex h-full items-center gap-3 sm:gap-4">
      <BoltFallback className="h-[92px] w-[92px] shrink-0 object-contain drop-shadow-[0_5px_0_rgba(11,19,36,0.10)] min-[380px]:h-[110px] min-[380px]:w-[110px] sm:h-[124px] sm:w-[124px]" />
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        {CHARACTER_ROWS.map(([key, value]) => (
          <div
            key={key}
            className="flex items-baseline justify-between gap-2 border-b-2 border-dashed border-ink/10 pb-1.5"
          >
            <span className="font-pixel text-[7px] text-ink/65">{key}</span>
            <span className="font-pixel text-[7px] text-ink">{value}</span>
          </div>
        ))}
        <div className="mt-1 flex gap-1.5" aria-hidden="true">
          {PALETTE_SWATCHES.map((color, index) => (
            <span
              key={color}
              className={`h-4 w-4 border-2 border-ink ${
                index === 0 ? 'outline-2 outline-offset-2 outline-ink' : ''
              }`}
              style={{ backgroundColor: color }}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
