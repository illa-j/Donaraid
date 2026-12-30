'use client';

import { cx } from '@/shared/lib/cx';
import type { Collection } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';

export function CollectionSidebar({
  collections,
  selected,
  isNew,
  onSelect,
}: {
  readonly collections: readonly Collection[];
  readonly selected: Collection | null;
  readonly isNew: boolean;
  readonly onSelect: (id: string) => void;
}) {
  return (
    <div className="dash-card h-fit p-3">
      <p className="px-2 py-1.5 font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
        Your collections ({collections.length})
      </p>
      {collections.length === 0 ? (
        <p className="px-2 py-3 text-[13px] leading-relaxed text-ink/60">
          No collections yet. Create your first one to group characters.
        </p>
      ) : (
        <ul className="mt-1 flex list-none flex-col gap-1">
          {collections.map((collection) => {
            const active = selected?.id === collection.id && !isNew;
            return (
              <li key={collection.id}>
                <button
                  type="button"
                  onClick={() => onSelect(collection.id)}
                  aria-current={active ? 'true' : undefined}
                  className={cx(
                    'flex w-full items-center justify-between gap-2 border-2 px-3 py-2.5 text-left transition-colors',
                    active
                      ? 'border-ink bg-mint text-ink shadow-[2px_2px_0_#0b1324]'
                      : 'border-transparent text-ink/75 hover:border-ink/20 hover:bg-mist',
                  )}
                >
                  <span className="min-w-0">
                    <span className="block truncate text-[14px] font-extrabold">
                      {collection.name}
                    </span>
                    <span className="mt-0.5 block text-[11px] font-semibold">
                      {collection.character_ids.length} character
                      {collection.character_ids.length === 1 ? '' : 's'} ·{' '}
                      {collection.is_public ? 'Public' : 'Private'}
                    </span>
                  </span>
                  <DashIcon name="arrow-right" size={14} />
                </button>
              </li>
            );
          })}
        </ul>
      )}
      <button
        type="button"
        onClick={() => onSelect('new')}
        className={cx(
          'mt-2 flex w-full items-center gap-2 border-2 border-dashed px-3 py-2.5 text-[13px] font-extrabold',
          isNew
            ? 'border-ink bg-ink text-white'
            : 'border-ink/25 text-ink/60 hover:border-ink hover:text-ink',
        )}
      >
        <DashIcon name="plus" size={15} />
        New collection
      </button>
    </div>
  );
}
