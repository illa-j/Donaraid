import { channelLabel } from '../../../_lib/live';
import type { Character, LiveChannel, Overlay } from '../../../_lib/types';

export function extensionOverlayLabel(
  overlay: Overlay,
  channels: readonly LiveChannel[],
  characters: readonly Character[],
): string {
  const character = characters.find((item) => item.id === overlay.character_id);
  const channel = channels.find((item) => item.id === overlay.channel_id);
  const channelPart = channel ? channelLabel(channel) : 'No channel';
  return `${character?.name ?? 'Overlay'} · ${channelPart}`;
}
