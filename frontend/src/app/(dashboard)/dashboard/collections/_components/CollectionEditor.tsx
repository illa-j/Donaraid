'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useCreateCollectionMutation,
  useUpdateCollectionMutation,
} from '../../../_lib/api/mutations';
import { firstFormError } from '../../../_lib/forms';
import { formatDate } from '../../../_lib/format';
import {
  collectionFormSchema,
  type CollectionFormValues,
} from '../../../_lib/schemas';
import type { Character, Collection } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { CollectionCharacters } from './CollectionCharacters';

export function CollectionEditor({
  collection,
  characters,
  onCreated,
  onDeleted,
}: {
  readonly collection: Collection | null;
  readonly characters: readonly Character[];
  readonly onCreated: (id: string) => void;
  readonly onDeleted: (id: string) => void;
}) {
  const isNew = !collection;
  const createCollection = useCreateCollectionMutation();
  const updateCollection = useUpdateCollectionMutation();
  const [serverError, setServerError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CollectionFormValues>({
    resolver: zodResolver(collectionFormSchema),
    defaultValues: {
      name: collection?.name ?? '',
      description: collection?.description ?? '',
      is_public: collection?.is_public ?? false,
    },
  });
  const error = firstFormError(errors, serverError);
  const pending = createCollection.isPending || updateCollection.isPending;

  const onSubmit = async (values: CollectionFormValues) => {
    setServerError(null);
    setNotice(null);
    try {
      if (!collection) {
        const created = await createCollection.mutateAsync({
          name: values.name,
          description: values.description,
          is_public: values.is_public,
        });
        onCreated(created.id);
        return;
      }
      await updateCollection.mutateAsync({
        id: collection.id,
        patch: {
          name: values.name,
          description: values.description,
          is_public: values.is_public,
        },
      });
      setNotice('Collection details saved.');
    } catch (cause) {
      setServerError(toApiErrorMessage(cause));
    }
  };

  return (
    <section className="dash-card p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b-2 border-dashed border-ink/10 pb-4">
        <div>
          <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
            {isNew ? 'New collection' : 'Edit collection'}
          </p>
          <h2 className="mt-2 text-[20px] leading-tight font-extrabold text-ink">
            {isNew ? 'Create a collection' : collection.name}
          </h2>
          {collection ? (
            <p className="mt-1 text-[12px] font-semibold text-ink/65">
              {collection.character_ids.length} character
              {collection.character_ids.length === 1 ? '' : 's'} · Updated{' '}
              {formatDate(collection.updated_at)}
            </p>
          ) : (
            <p className="mt-1 text-[13px] text-ink/60">
              Name the collection, then add characters to it.
            </p>
          )}
        </div>
        {collection ? (
          <InlineConfirm
            label="Delete collection"
            confirmLabel="Delete collection"
            onConfirm={() => onDeleted(collection.id)}
          />
        ) : null}
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="mt-5" noValidate>
        <div className="flex flex-col gap-4">
          <div>
            <label htmlFor="collection-name" className="dash-label">
              Name <span aria-hidden="true">*</span>
            </label>
            <input
              id="collection-name"
              className="dash-input"
              maxLength={100}
              placeholder="e.g. Late-night stream squad"
              aria-invalid={Boolean(errors.name)}
              {...register('name')}
            />
          </div>
          <div>
            <label htmlFor="collection-description" className="dash-label">
              Description
            </label>
            <textarea
              id="collection-description"
              className="dash-textarea"
              maxLength={500}
              placeholder="What is this collection for?"
              aria-invalid={Boolean(errors.description)}
              {...register('description')}
            />
          </div>
          <label className="flex cursor-pointer items-start gap-3 border-2 border-ink/15 bg-mist p-3">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 accent-[#0b1324]"
              {...register('is_public')}
            />
            <span>
              <span className="block text-[13px] font-extrabold text-ink">
                Public collection
              </span>
              <span className="mt-0.5 block text-[12px] leading-relaxed text-ink/65">
                Public collections are shown in the public collections endpoint.
              </span>
            </span>
          </label>

          {error ? (
            <p
              role="alert"
              className="border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]"
            >
              {error}
            </p>
          ) : null}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-dashed border-ink/10 pt-4">
            <p
              role={notice ? 'status' : undefined}
              className="text-[13px] font-semibold text-[#047857]"
            >
              {notice}
            </p>
            <button
              type="submit"
              className="dash-btn dash-btn--primary"
              disabled={pending}
            >
              <DashIcon name={isNew ? 'plus' : 'edit'} size={15} />
              {pending
                ? 'Saving…'
                : isNew
                  ? 'Create collection'
                  : 'Save changes'}
            </button>
          </div>
        </div>
      </form>

      {collection ? (
        <CollectionCharacters collection={collection} characters={characters} />
      ) : (
        <p className="mt-5 border-t-2 border-dashed border-ink/10 pt-4 text-[12px] leading-relaxed text-ink/65">
          Save the collection first to add characters to it.
        </p>
      )}
    </section>
  );
}
