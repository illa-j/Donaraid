import type { FeatureVisualId } from '../../data/features';
import { PixelIcon } from '../../ui/PixelIcon';

const GIFT_MAP = [
  {
    icon: 'rose',
    name: 'ROSE',
    price: 1,
    action: 'Blows a kiss',
    tint: '#ffe3ec',
  },
  {
    icon: 'guitar',
    name: 'GUITAR',
    price: 50,
    action: 'Riff solo',
    tint: '#ede9fe',
  },
  {
    icon: 'rocket',
    name: 'ROCKET',
    price: 500,
    action: 'Blast-off + remix',
    tint: '#ffedd5',
  },
] as const;

const WAVEFORM = [
  30, 55, 80, 45, 95, 65, 40, 85, 60, 100, 70, 45, 90, 55, 35, 60,
];

const SWATCHES = [
  '#3ef2c8',
  '#22d3ee',
  '#3b82f6',
  '#ffd23f',
  '#ff5c8a',
  '#a78bfa',
];

const BARS = [34, 48, 40, 62, 55, 78, 70, 92, 84, 66, 58, 44];
const PEAK_INDEX = 7;

function GiftMapVisual() {
  return (
    <div className="mt-auto grid gap-2.5 pt-6 sm:grid-cols-3">
      {GIFT_MAP.map((item) => (
        <div
          key={item.name}
          className="flex flex-col gap-3 border-2 border-ink/10 bg-mist p-3"
        >
          <div className="flex items-center justify-between gap-3">
            <span
              className="flex h-9 w-9 items-center justify-center border-2 border-ink"
              style={{ backgroundColor: item.tint }}
            >
              <PixelIcon name={item.icon} size={20} />
            </span>
            <span className="font-pixel text-[7px] leading-none text-ink/65">
              {item.price} {item.price === 1 ? 'COIN' : 'COINS'}
            </span>
          </div>
          <div>
            <p className="font-pixel text-[8px] leading-none text-ink">
              {item.name}
            </p>
            <p className="mt-2.5 text-[14px] leading-tight font-extrabold text-ink">
              {item.action}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}

function ChatVisual() {
  return (
    <div className="mt-auto flex flex-col gap-2 pt-6">
      <div className="max-w-[88%] self-start border-2 border-ink/10 bg-mist px-3 py-2 text-[13px] leading-snug font-semibold text-ink/80">
        <span className="font-extrabold text-cyan-700">pixel_fan</span> okay but
        can you sing?
      </div>
      <div className="max-w-[90%] self-end border-2 border-ink bg-[#e9fbf6] px-3 py-2 text-[13px] leading-snug font-semibold text-ink/80 shadow-[2px_2px_0_#0b1324]">
        <span className="font-extrabold text-emerald-700">DONA</span> Only if
        you ask nicely. Requests?
      </div>
      <div className="max-w-[88%] self-start border-2 border-ink/10 bg-mist px-3 py-2 text-[13px] leading-snug font-semibold text-ink/80">
        <span className="font-extrabold text-cyan-700">pixel_fan</span> sea
        shanty. now.
      </div>
    </div>
  );
}

function WaveformVisual() {
  return (
    <div className="mt-auto pt-6">
      <div
        className="flex h-[86px] items-end gap-1.5 border-2 border-ink/10 bg-mist p-3"
        aria-hidden="true"
      >
        {WAVEFORM.map((height, index) => (
          <span
            key={index}
            className="min-w-0 flex-1 bg-gradient-to-t from-blue-600 via-cyan-500 to-emerald-400"
            style={{ height: `${height}%` }}
          />
        ))}
      </div>
      <div className="mt-2.5 flex items-center justify-between gap-2">
        <span className="font-pixel text-[7px] text-ink/65">
          TTS · LIP-SYNC
        </span>
        <span className="font-pixel text-[7px] text-ink/65">TONE: PLAYFUL</span>
      </div>
    </div>
  );
}

function AutopilotVisual() {
  return (
    <div className="mt-auto grid grid-cols-2 gap-2.5 pt-6">
      <div className="flex flex-col justify-between border-2 border-ink/10 bg-mist p-3">
        <span className="text-gradient font-pixel text-[24px] leading-none">
          24/7
        </span>
        <span className="mt-4 font-pixel text-[7px] leading-[1.5] text-ink/65">
          NEVER
          <br />
          OFF-SCRIPT
        </span>
      </div>
      <div className="flex flex-col justify-between border-2 border-ink/10 bg-mist p-3">
        <span className="font-pixel text-[24px] leading-none text-ink">0</span>
        <span className="mt-4 font-pixel text-[7px] leading-[1.5] text-ink/65">
          BREAKS
          <br />
          TAKEN
        </span>
      </div>
    </div>
  );
}

function SwatchesVisual() {
  return (
    <div className="mt-auto pt-6">
      <div
        className="grid grid-cols-6 gap-2 border-2 border-ink/10 bg-mist p-3"
        aria-hidden="true"
      >
        {SWATCHES.map((color, index) => (
          <span
            key={color}
            className={`aspect-square w-full border-2 border-ink ${
              index === 0 ? 'outline-2 outline-offset-2 outline-ink' : ''
            }`}
            style={{ backgroundColor: color }}
          />
        ))}
      </div>
      <p className="mt-2.5 font-pixel text-[7px] text-ink/65">
        PALETTE_01 · MINT
      </p>
    </div>
  );
}

function AnalyticsVisual() {
  return (
    <div className="border-2 border-ink/10 bg-mist p-4">
      <div className="flex items-center justify-between gap-3">
        <span className="font-pixel text-[7px] text-ink/65">LAST 7 DAYS</span>
        <span className="font-pixel text-[8px] text-ink">
          GIFTS SENT: 1,284
        </span>
      </div>
      <div className="mt-4 flex h-[112px] items-end gap-1.5" aria-hidden="true">
        {BARS.map((height, index) => (
          <span
            key={index}
            className={`min-w-0 flex-1 border-t-2 border-ink ${
              index === PEAK_INDEX
                ? 'bg-coin'
                : 'bg-gradient-to-t from-blue-600 via-cyan-500 to-emerald-400'
            }`}
            style={{ height: `${height}%` }}
          />
        ))}
      </div>
      <div className="mt-3 flex items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-2.5">
        <span className="font-pixel text-[7px] text-ink/65">PEAK: 21:00</span>
        <span className="font-pixel text-[7px] text-ink/65">
          TOP ACTION: RIFF SOLO
        </span>
      </div>
    </div>
  );
}

interface FeatureVisualProps {
  readonly visual: FeatureVisualId;
}

export function FeatureVisual({ visual }: FeatureVisualProps) {
  if (visual === 'gift-map') return <GiftMapVisual />;
  if (visual === 'chat') return <ChatVisual />;
  if (visual === 'waveform') return <WaveformVisual />;
  if (visual === 'autopilot') return <AutopilotVisual />;
  if (visual === 'swatches') return <SwatchesVisual />;
  return <AnalyticsVisual />;
}
