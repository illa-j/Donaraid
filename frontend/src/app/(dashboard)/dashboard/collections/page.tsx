'use client';

import { useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useDeleteCollectionMutation } from '../../_lib/api/mutations';
import {
  useCharacters,
  useCollections,
  useHydrated,
} from '../../_lib/selectors';
import { DashIcon } from '../../_components/DashIcon';
import { PageHeader } from '../../_components/PageHeader';
import { CollectionEditor } from './_components/CollectionEditor';
import { CollectionSidebar } from './_components/CollectionSidebar';

export default function CollectionsPage() {
  const hydrated = useHydrated();
  const collections = useCollections();
  const characters = useCharacters();
  const deleteCollection = useDeleteCollectionMutation();
  const [selectedId, setSelectedId] = useState('');
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading collections…
      </div>
    );
  }

  const selected =
    selectedId === 'new'
      ? null
      : (collections.find((item) => item.id === selectedId) ??
        collections[0] ??
        null);
  const isNew = selectedId === 'new' || !selected;

  const select = (id: string) => {
    setSelectedId(id);
    setNotice(null);
    setError(null);
  };

  const handleDelete = async (id: string) => {
    const remaining = collections.filter((item) => item.id !== id);
    setError(null);
    try {
      await deleteCollection.mutateAsync(id);
      setSelectedId(remaining[0]?.id ?? 'new');
      setNotice('Collection deleted.');
    } catch (cause) {
      setError(toApiErrorMessage(cause));
    }
  };

  return (
    <div>
      <PageHeader
        title="Collections"
        description="Group characters into collections for different shows, themes or moods. Collections can stay private or be shared publicly."
        actions={
          <button
            type="button"
            className="dash-btn dash-btn--primary"
            onClick={() => select('new')}
          >
            <DashIcon name="plus" size={16} />
            New collection
          </button>
        }
      />

      {notice ? (
        <p
          role="status"
          className="mb-4 border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]"
        >
          {notice}
        </p>
      ) : null}
      {error ? (
        <p
          role="alert"
          className="mb-4 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
        >
          {error}
        </p>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[280px_minmax(0,1fr)]">
        <CollectionSidebar
          collections={collections}
          selected={selected}
          isNew={isNew}
          onSelect={select}
        />
        <CollectionEditor
          key={selected?.id ?? 'new'}
          collection={selected}
          characters={characters}
          onCreated={(id) => {
            setSelectedId(id);
            setNotice('Collection created.');
            setError(null);
          }}
          onDeleted={handleDelete}
        />
      </div>
    </div>
  );
}
