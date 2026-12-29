import { CHARACTER_PIPELINE } from '../../data/characters';
import { PixelIcon } from '../../ui/PixelIcon';

/** "Create your own" pipeline: Nano Banana photo → 3D model → AI animations. */
export function CharacterLab() {
  return (
    <div className="characters-lab flex h-full flex-col border-2 border-white/15 p-5 sm:p-7 md:p-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="font-pixel text-[10px] leading-none tracking-[0.08em] text-mint">
            CHARACTER LAB
          </p>
          <h3 className="mt-4 text-[24px] leading-tight font-extrabold tracking-[-0.02em] text-white">
            From one idea to a 3D star.
          </h3>
        </div>
        <span className="border border-white/15 px-2 py-1.5 font-pixel text-[8px] leading-none text-white/60">
          NO 3D SKILLS
        </span>
      </div>

      <ol className="mt-7 flex list-none flex-col">
        {CHARACTER_PIPELINE.map((step, index) => (
          <li
            key={step.number}
            className={`flex gap-4 sm:gap-5 ${
              index > 0
                ? 'mt-6 border-t-2 border-dashed border-white/10 pt-6'
                : ''
            }`}
          >
            <span
              className="flex h-14 w-14 flex-none items-center justify-center border-2 border-ink shadow-[2px_2px_0_#3ef2c8]"
              style={{ backgroundColor: step.tint }}
            >
              <PixelIcon name={step.icon} size={26} />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
                <span className="font-pixel text-[8px] leading-none text-mint">
                  {step.number}
                </span>
                <span className="border border-white/15 px-2 py-1 font-pixel text-[7px] leading-none text-white/60">
                  {step.tag}
                </span>
              </div>
              <h4 className="mt-2.5 text-[18px] leading-tight font-extrabold text-white">
                {step.title}
              </h4>
              <p className="mt-1.5 text-[14px] leading-relaxed text-white/65">
                {step.description}
              </p>
              {step.chips ? (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {step.chips.map((chip) => (
                    <span
                      key={chip}
                      className="border border-white/15 bg-white/5 px-2 py-1.5 font-pixel text-[7px] leading-none text-white/70"
                    >
                      {chip}
                    </span>
                  ))}
                  {step.aiChip ? (
                    <span className="border-2 border-mint bg-mint/10 px-2 py-1.5 font-pixel text-[7px] leading-none text-mint">
                      {step.aiChip}
                    </span>
                  ) : null}
                </div>
              ) : null}
            </div>
          </li>
        ))}
      </ol>

      <p className="mt-7 flex items-start gap-2.5 border-t-2 border-dashed border-white/10 pt-5 text-[13px] leading-relaxed font-semibold text-white/55">
        <PixelIcon name="spark" size={12} className="mt-1 shrink-0" />
        Then map each animation to any gift — and your character is ready for
        TikTok Live and YouTube Live.
      </p>
    </div>
  );
}
