'use client';

import { memo, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useDeleteChannelMutation,
  useUpdateChannelMutation,
} from '../../../_lib/api/mutations';
import { formatDate } from '../../../_lib/format';
import { channelLabel } from '../../../_lib/live';
import { useChannelIsLive } from '../../../_lib/selectors';
import type { LiveChannel } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { PlatformBadge } from '../../../_components/StatusBadge';
import { ChannelEditForm } from './ChannelEditForm';

function ChannelCardInner({ channel }: { readonly channel: LiveChannel }) {
  const [editing, setEditing] = useState(false);
  const [message, setMessage] = useState<{
    tone: 'ok' | 'error';
    text: string;
  } | null>(null);
  const inLiveSession = useChannelIsLive(channel.id);
  const updateChannel = useUpdateChannelMutation();
  const deleteChannel = useDeleteChannelMutation();
  const pending = updateChannel.isPending || deleteChannel.isPending;

  const toggleActive = async () => {
    setMessage(null);
    if (channel.is_active && inLiveSession) {
      setMessage({
        tone: 'error',
        text: 'End the active live session before deactivating this channel.',
      });
      return;
    }
    try {
      await updateChannel.mutateAsync({
        id: channel.id,
        patch: { is_active: !channel.is_active },
      });
    } catch (cause) {
      setMessage({
        tone: 'error',
        text: toApiErrorMessage(cause),
      });
    }
  };

  const handleDelete = async () => {
    setMessage(null);
    if (inLiveSession) {
      setMessage({
        tone: 'error',
        text: 'End the active live session before removing this channel.',
      });
      return;
    }
    try {
      await deleteChannel.mutateAsync(channel.id);
    } catch (cause) {
      setMessage({
        tone: 'error',
        text: toApiErrorMessage(cause),
      });
    }
  };

  return (
    <article className="dash-card p-4 sm:p-5">
      <div className="flex flex-wrap items-start gap-4">
        <span className="flex h-12 w-12 flex-none items-center justify-center border-2 border-ink bg-mist font-pixel text-[14px] text-ink">
          {channelLabel(channel).charAt(0).toUpperCase()}
        </span>
        <div className="min-w-[200px] flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <PlatformBadge platform={channel.platform} />
            <span
              className={
                channel.is_active
                  ? 'dash-badge dash-badge--success'
                  : 'dash-badge dash-badge--neutral'
              }
            >
              {channel.is_active ? 'Active' : 'Inactive'}
            </span>
            {inLiveSession ? (
              <span className="dash-badge dash-badge--danger">On air</span>
            ) : null}
          </div>
          <h3 className="mt-2 text-[17px] font-extrabold break-words text-ink">
            {channelLabel(channel)}
          </h3>
          <p className="mt-0.5 text-[13px] font-semibold break-words text-ink/65">
            {channel.handle ?? 'No handle'} · ID {channel.external_channel_id}
          </p>
          <p className="mt-1 text-[11px] font-medium text-ink/60">
            Connected {formatDate(channel.connected_at)}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            disabled={pending}
            onClick={() => {
              setMessage(null);
              setEditing((value) => !value);
            }}
          >
            <DashIcon name="edit" size={14} />
            {editing ? 'Close' : 'Edit'}
          </button>
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            disabled={pending}
            onClick={() => void toggleActive()}
          >
            {channel.is_active ? 'Deactivate' : 'Activate'}
          </button>
          <InlineConfirm
            label="Delete"
            confirmLabel="Delete channel"
            disabled={pending}
            onConfirm={() => void handleDelete()}
          />
        </div>
      </div>
      {message ? (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={
            message.tone === 'error'
              ? 'mt-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]'
              : 'mt-4 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]'
          }
        >
          {message.text}
        </p>
      ) : null}
      {editing ? (
        <ChannelEditForm
          key={channel.id}
          channel={channel}
          onCancel={() => {
            setEditing(false);
            setMessage(null);
          }}
          onDone={(next) => {
            setMessage(next);
            if (next.tone === 'ok') setEditing(false);
          }}
        />
      ) : null}
    </article>
  );
}

export const ChannelCard = memo(ChannelCardInner);
