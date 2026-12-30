import { HelpCard } from '../../../_components/HelpCard';

export function OverlaysHelpCard() {
  return (
    <HelpCard title="What is an overlay and how to set it up" className="mb-5">
      <p>
        An overlay is the layer on top of your stream in OBS. It renders your
        character, speech bubble, background and effect bursts. Each overlay has
        a permanent browser-source URL with a secret token — anyone with the URL
        can open it, so keep it private and rotate the token if it leaks.
      </p>
      <ol className="mt-2 flex list-decimal flex-col gap-1 pl-5">
        <li>
          Connect a live channel, then create an overlay and choose both the
          character and the channel it listens to.
        </li>
        <li>
          Press <strong className="font-extrabold text-ink">Customize</strong>{' '}
          to open the scene editor: pick a theme or upload your own image /
          video background, add ambient effects, event reactions and layout.
        </li>
        <li>
          Copy the browser source URL and paste it into OBS (Browser Source,
          e.g. 1080 × 1920 for vertical, 1920 × 1080 for horizontal).
        </li>
        <li>
          Create triggers in Triggers so incoming gifts, follows and paid
          follows know which animation and line to play.
        </li>
        <li>
          Copy the ingest token once after creating/rotating it, post events to
          <code className="font-mono text-[12px]">
            /api/v1/live/ingest
          </code>{' '}
          with the <code className="font-mono text-[12px]">X-Ingest-Token</code>{' '}
          header, or use a test event from Live studio or the overlay card.
        </li>
      </ol>
      <p className="mt-2">
        <strong className="font-extrabold text-ink">Good to know:</strong> scene
        settings, presets, uploaded images and videos are stored only in this
        browser (Uploaded videos use IndexedDB; use Advanced → Export / Import
        JSON to move a scene). The preview inside Customize runs the real
        overlay page, so what you see is what OBS renders.
      </p>
    </HelpCard>
  );
}
