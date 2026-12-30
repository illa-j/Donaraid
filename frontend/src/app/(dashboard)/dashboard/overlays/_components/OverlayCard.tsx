'use client';

import { memo } from 'react';
import { backgroundSwatchStyle } from '@/app/overlay/_lib/scene-config';
import { overlaySourceUrl } from '../../../_lib/live';
import {
  useCharacterById,
  useCharacters,
  useOverlayById,
  useOverlayIsLive,
} from '../../../_lib/selectors';
import { OverlayCardHeader } from './overlay-card/OverlayCardHeader';
import { OverlaySourceUrl } from './overlay-card/OverlaySourceUrl';
import { OverlayTargetCharacter } from './overlay-card/OverlayTargetCharacter';
import { useOverlayCardActions } from './overlay-card/useOverlayCardActions';

function OverlayCardInner({
  overlayId,
  onEdit,
}: {
  readonly overlayId: string;
  readonly onEdit: (overlayId: string) => void;
}) {
  const overlay = useOverlayById(overlayId);
  const characters = useCharacters();
  const character = useCharacterById(overlay?.character_id);
  const inLiveSession = useOverlayIsLive(overlayId);
  const { message, pending, copyUrl, toggleActive, rotate, remove } =
    useOverlayCardActions(overlayId);

  if (!overlay) return null;
  const origin =
    typeof window !== 'undefined' ? window.location.origin : undefined;
  const url = overlaySourceUrl(overlay.token, origin);

  return (
    <article className="dash-card p-4 sm:p-5">
      <OverlayCardHeader
        overlay={overlay}
        character={character}
        inLiveSession={inLiveSession}
        pending={pending}
        sceneSwatchStyle={backgroundSwatchStyle(overlay.settings.background)}
        onEdit={() => onEdit(overlayId)}
        onToggle={() => void toggleActive(overlay, inLiveSession)}
        onRotate={() => void rotate()}
        onDelete={() => void remove()}
      />
      <OverlayTargetCharacter
        overlay={overlay}
        character={character}
        characters={characters}
        inLiveSession={inLiveSession}
      />
      <OverlaySourceUrl
        url={url}
        token={overlay.token}
        onCopy={() => void copyUrl(url)}
      />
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
