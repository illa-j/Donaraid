export function ObsSetupSection() {
  return (
    <section className="border-2 border-dashed border-ink/30 bg-white p-5">
      <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
        OBS setup
      </p>
      <ol className="mt-3 flex list-decimal flex-col gap-2 pl-4 text-[13px] leading-relaxed text-ink/65">
        <li>Add a Browser Source in OBS.</li>
        <li>Paste the overlay URL from above.</li>
        <li>
          Set width/height to your canvas (for example 1080 × 1920 for vertical
          live) and enable transparent background — pick the Transparent scene
          if you want the stream behind the overlay.
        </li>
      </ol>
      <p className="mt-3 text-[12px] leading-relaxed text-ink/65">
        Scene settings, presets and effects live in this browser only. The
        overlay page connects to the realtime gateway automatically and plays
        queued actions from your events. Keep the preview or overlay open while
        sending test events from Live studio or your ingest tool.
      </p>
    </section>
  );
}
