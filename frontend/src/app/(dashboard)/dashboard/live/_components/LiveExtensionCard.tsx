'use client';

import { useMemo, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useCreateLiveExtensionPairingCodeMutation,
  useRevokeLiveExtensionConnectionMutation,
} from '../../../_lib/api/mutations';
import { formatDateTime } from '../../../_lib/format';
import { useLiveExtensionConnections } from '../../../_lib/selectors';
import type {
  Character,
  LiveChannel,
  LiveExtensionPairingCode,
  Overlay,
} from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { LiveExtensionConnections } from './LiveExtensionConnections';
import { extensionOverlayLabel } from './live-extension-label';

export function LiveExtensionCard({
  overlays,
  channels,
  characters,
}: {
  readonly overlays: readonly Overlay[];
  readonly channels: readonly LiveChannel[];
  readonly characters: readonly Character[];
}) {
  const connections = useLiveExtensionConnections();
  const createPairingCode = useCreateLiveExtensionPairingCodeMutation();
  const revokeConnection = useRevokeLiveExtensionConnectionMutation();
  const tiktokOverlays = useMemo(
    () =>
      overlays.filter(
        (overlay) =>
          channels.find((channel) => channel.id === overlay.channel_id)
            ?.platform === 'tiktok_live',
      ),
    [overlays, channels],
  );
  const [selectedOverlayId, setSelectedOverlayId] = useState('');
  const resolvedOverlayId = tiktokOverlays.some(
    (overlay) => overlay.id === selectedOverlayId,
  )
    ? selectedOverlayId
    : (tiktokOverlays[0]?.id ?? '');
  const [pairing, setPairing] = useState<LiveExtensionPairingCode | null>(null);
  const [message, setMessage] = useState<{
    tone: 'ok' | 'error';
    text: string;
  } | null>(null);
  const pending = createPairingCode.isPending || revokeConnection.isPending;

  const generateCode = async () => {
    if (!resolvedOverlayId) return;
    setMessage(null);
    try {
      setPairing(await createPairingCode.mutateAsync(resolvedOverlayId));
      setMessage({
        tone: 'ok',
        text: 'Pairing code ready. Enter it in the extension popup.',
      });
    } catch (cause) {
      setPairing(null);
      setMessage({ tone: 'error', text: toApiErrorMessage(cause) });
    }
  };

  const revoke = async (connectionId: string) => {
    setMessage(null);
    try {
      await revokeConnection.mutateAsync(connectionId);
    } catch (cause) {
      setMessage({ tone: 'error', text: toApiErrorMessage(cause) });
    }
  };

  const copyCode = async () => {
    if (!pairing) return;
    try {
      await navigator.clipboard.writeText(pairing.code);
      setMessage({ tone: 'ok', text: 'Pairing code copied.' });
    } catch {
      setMessage({
        tone: 'error',
        text: 'Could not copy the code. Select and copy it manually.',
      });
    }
  };

  return (
    <section className="dash-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
            TikTok Live input
          </p>
          <h2 className="mt-2 text-[18px] font-extrabold text-ink">
            TikTok Live extension
          </h2>
        </div>
        <span className="dash-badge dash-badge--neutral">Chrome / Edge</span>
      </div>
      <p className="mt-2 text-[13px] leading-relaxed text-ink/65">
        Install the Donaraid TikTok Live Connector extension, generate a
        one-time pairing code for an overlay, and enter it in the extension
        popup. Keep your TikTok Live tab open in the same browser while
        streaming; gifts and follows are sent to Donaraid automatically.
      </p>
      <div className="mt-4 flex flex-col gap-3 border-t-2 border-dashed border-ink/10 pt-4">
        {tiktokOverlays.length === 0 ? (
          <p className="text-[12px] leading-relaxed font-semibold text-ink/65">
            Create an overlay bound to a TikTok Live channel to pair the
            extension.
          </p>
        ) : (
          <>
            <label htmlFor="live-extension-overlay" className="dash-label">
              Overlay for extension
            </label>
            <select
              id="live-extension-overlay"
              className="dash-select"
              value={resolvedOverlayId}
              disabled={pending}
              onChange={(event) => {
                setSelectedOverlayId(event.target.value);
                setPairing(null);
                setMessage(null);
              }}
            >
              {tiktokOverlays.map((overlay) => (
                <option key={overlay.id} value={overlay.id}>
                  {extensionOverlayLabel(overlay, channels, characters)}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="dash-btn dash-btn--primary dash-btn--sm self-start"
              disabled={pending || !resolvedOverlayId}
              onClick={() => void generateCode()}
            >
              <DashIcon name="plus" size={14} />
              {createPairingCode.isPending
                ? 'Generating…'
                : 'Generate pairing code'}
            </button>
          </>
        )}
        {pairing ? (
          <div className="border-2 border-ink/15 bg-mist p-3">
            <p className="dash-label">Pairing code</p>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <code className="font-mono text-[20px] font-extrabold tracking-[0.15em] text-ink">
                {pairing.code}
              </code>
              <button
                type="button"
                className="dash-btn dash-btn--secondary dash-btn--sm"
                onClick={() => void copyCode()}
              >
                Copy
              </button>
            </div>
            <p className="mt-1 text-[11px] font-semibold text-ink/60">
              Single use · expires {formatDateTime(pairing.expires_at)}
            </p>
          </div>
        ) : null}
        {message ? (
          <p
            role={message.tone === 'error' ? 'alert' : 'status'}
            className={
              message.tone === 'error'
                ? 'border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]'
                : 'border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]'
            }
          >
            {message.text}
          </p>
        ) : null}
      </div>
      <LiveExtensionConnections
        connections={connections}
        overlays={overlays}
        channels={channels}
        characters={characters}
        pending={pending}
        onRevoke={(connectionId) => void revoke(connectionId)}
      />
    </section>
  );
}
