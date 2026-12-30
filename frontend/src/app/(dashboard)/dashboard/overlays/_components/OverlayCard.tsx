'use client';

import { memo } from 'react';
import { backgroundSwatchStyle } from '@/app/overlay/_lib/scene-config';
import { overlaySourceUrl } from '../../../_lib/live';
import {
  useCharacterById,
  useCharacters,
  useChannelById,
  useLiveChannels,
  useOverlayById,
} from '../../../_lib/selectors';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { TestEventPanel } from '../../live/_components/TestEventPanel';
import { OverlayCardHeader } from './overlay-card/OverlayCardHeader';
import { OverlaySourceUrl } from './overlay-card/OverlaySourceUrl';
import { OverlayTargetCharacter } from './overlay-card/OverlayTargetCharacter';
import { OverlayTargetChannel } from './overlay-card/OverlayTargetChannel';
import { useOverlayCardActions } from './overlay-card/useOverlayCardActions';

function OverlayCardInner({
  overlayId,
  onEdit,
  onIngestToken,
}: {
  readonly overlayId: string;
  readonly onEdit: (overlayId: string) => void;
  readonly onIngestToken?: (overlayId: string, token: string) => void;
}) {
  const overlay = useOverlayById(overlayId);
  const characters = useCharacters();
  const character = useCharacterById(overlay?.character_id);
  const channels = useLiveChannels();
  const channel = useChannelById(overlay?.channel_id);
  const {
    message,
    pending,
    copyUrl,
    toggleActive,
    changeChannel,
    rotate,
    rotateIngest,
    remove,
  } = useOverlayCardActions(overlayId, onIngestToken);

  if (!overlay) return null;
  const origin =
    typeof window !== 'undefined' ? window.location.origin : undefined;
  const url = overlaySourceUrl(overlay.token, origin);

  return (
    <article className="dash-card p-4 sm:p-5">
      <OverlayCardHeader
        overlay={overlay}
        character={character}
        pending={pending}
        sceneSwatchStyle={backgroundSwatchStyle(overlay.settings.background)}
        onEdit={() => onEdit(overlayId)}
        onToggle={() => void toggleActive(overlay)}
        onRotate={() => void rotate()}
        onDelete={() => void remove()}
      />
      <OverlayTargetCharacter
        overlay={overlay}
        character={character}
        characters={characters}
      />
      <OverlayTargetChannel
        overlay={overlay}
        channels={channels}
        pending={pending}
        onChange={(channelId) => void changeChannel(overlay, channelId)}
      />
      <OverlaySourceUrl
        url={url}
        token={overlay.token}
        onCopy={() => void copyUrl(url)}
      />
      <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
        <p className="dash-label">Event ingest</p>
        <p className="text-[12px] leading-relaxed text-ink/65">
          Send platform events to{' '}
          <code className="font-mono text-[11px]">
            POST /api/v1/live/ingest
          </code>{' '}
          with the <code className="font-mono text-[11px]">X-Ingest-Token</code>{' '}
          header for{' '}
          {channel ? (
            <span className="font-bold text-ink">
              {channel.platform === 'youtube' ? 'YouTube' : 'TikTok Live'}
            </span>
          ) : (
            'this channel'
          )}
          . The ingest token is only returned when the overlay is created or
          when you rotate it.
        </p>
        <div className="mt-2">
          <InlineConfirm
            label="Rotate ingest token"
            confirmLabel="Rotate ingest token"
            disabled={pending}
            onConfirm={() => void rotateIngest()}
          />
        </div>
      </div>
      <details className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
        <summary className="cursor-pointer text-[13px] font-extrabold text-ink">
          Send a test event
        </summary>
        <div className="mt-3">
          <TestEventPanel
            overlay={overlay}
            idPrefix={`overlay-test-${overlay.id}`}
            embedded
          />
        </div>
      </details>
      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={
            message.tone === 'error'
              ? 'mt-3 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]'
              : 'mt-3 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]'
          }
        >
          {message.text}
        </p>
      ) : null}
    </article>
  );
}

export const OverlayCard = memo(OverlayCardInner);
