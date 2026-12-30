import { HelpCard } from '../../../_components/HelpCard';

export function OverviewHelpCard() {
  return (
    <HelpCard title="How the studio fits together" className="mb-6">
      <p>
        Donaraid turns stream activity into a live show. Here is the whole flow
        in four steps — open any card below or use the sidebar to jump in.
      </p>
      <ol className="mt-2 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <li className="border-2 border-ink/10 bg-mist p-2.5">
          <strong className="block font-extrabold text-ink">
            1. Characters
          </strong>
          Create or generate your 3D cast. Each character owns its animations.
        </li>
        <li className="border-2 border-ink/10 bg-mist p-2.5">
          <strong className="block font-extrabold text-ink">
            2. Overlay scene
          </strong>
          In Overlays, Customize chooses the background (image or video too),
          effects, reactions, bubble and character layout.
        </li>
        <li className="border-2 border-ink/10 bg-mist p-2.5">
          <strong className="block font-extrabold text-ink">3. Triggers</strong>
          In Triggers, map an incoming stream event to an animation and a line:
          e.g. TikTok Rose → wave + &ldquo;Aww, a rose for me?&rdquo;.
        </li>
        <li className="border-2 border-ink/10 bg-mist p-2.5">
          <strong className="block font-extrabold text-ink">
            4. Live studio
          </strong>
          Open the overlay preview, copy its OBS URL and send a test event or
          post to the ingest endpoint to watch the queue and effects.
        </li>
      </ol>
      <p className="mt-2 text-[12px]">
        <strong className="font-extrabold text-ink">Event</strong> = what
        happened on stream (gift, follow, paid follow).{' '}
        <strong className="font-extrabold text-ink">Trigger</strong> = the rule
        deciding what plays.{' '}
        <strong className="font-extrabold text-ink">Reaction</strong> = the
        burst effect on the overlay. Events are logged in Live events;
        failed/ignored ones explain what went wrong.
      </p>
    </HelpCard>
  );
}
