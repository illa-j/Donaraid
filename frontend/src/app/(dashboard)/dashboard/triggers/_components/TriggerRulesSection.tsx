'use client';

import { useMemo } from 'react';
import { resolveAnimationClip } from '@/app/overlay/_lib/animation-clips';
import type { Animation, Character, LiveTrigger } from '../../../_lib/types';
import { EmptyState } from '../../../_components/EmptyState';
import { TriggerCard } from './TriggerCard';
import { TriggerFilters, type TriggerFilterValues } from './TriggerFilters';

export function TriggerRulesSection({
  triggersAll,
  triggers,
  characters,
  animations,
  editingId,
  filters,
  onFiltersChange,
  onClearFilters,
  onToggle,
  onDelete,
  onEdit,
}: {
  readonly triggersAll: readonly LiveTrigger[];
  readonly triggers: readonly LiveTrigger[];
  readonly characters: readonly Character[];
  readonly animations: readonly Animation[];
  readonly editingId: string | null;
  readonly filters: TriggerFilterValues;
  readonly onFiltersChange: (patch: Partial<TriggerFilterValues>) => void;
  readonly onClearFilters: () => void;
  readonly onToggle: (trigger: LiveTrigger) => void;
  readonly onDelete: (trigger: LiveTrigger) => void;
  readonly onEdit: (trigger: LiveTrigger) => void;
}) {
  const charactersById = useMemo(
    () => new Map(characters.map((character) => [character.id, character])),
    [characters],
  );
  const animationsById = useMemo(
    () => new Map(animations.map((animation) => [animation.id, animation])),
    [animations],
  );
  return (
    <section>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-[18px] font-extrabold text-ink">Trigger rules</h2>
        <span className="dash-badge dash-badge--neutral">
          {triggersAll.length} total
        </span>
      </div>
      <TriggerFilters
        values={filters}
        shown={triggers.length}
        total={triggersAll.length}
        onChange={onFiltersChange}
        onClear={onClearFilters}
      />
      {triggersAll.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="triggers"
            title="No live triggers yet"
            description="Create a rule on the right so gifts, follows and memberships make your character perform."
          />
        </div>
      ) : triggers.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="triggers"
            title="No triggers match these filters"
            description="Try a different search, platform or event type."
            action={
              <button
                type="button"
                className="dash-btn dash-btn--secondary"
                onClick={onClearFilters}
              >
                Clear filters
              </button>
            }
          />
        </div>
      ) : (
        <ul className="flex list-none flex-col gap-4">
          {triggers.map((trigger) => {
            const animationRecord = trigger.animation_id
              ? animationsById.get(trigger.animation_id)
              : undefined;
            return (
              <li key={trigger.id}>
                <TriggerCard
                  trigger={trigger}
                  characterName={
                    charactersById.get(trigger.character_id)?.name ??
                    'Deleted character'
                  }
                  animationName={animationRecord?.name ?? null}
                  mappedClip={resolveAnimationClip(animationRecord)}
                  isEditing={editingId === trigger.id}
                  onToggle={onToggle}
                  onDelete={onDelete}
                  onEdit={onEdit}
                />
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
