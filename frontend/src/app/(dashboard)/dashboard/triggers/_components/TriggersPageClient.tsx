'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import {
  useAnimations,
  useCharacters,
  useHydrated,
  useLiveTriggers,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PageHeader } from '../../../_components/PageHeader';
import { TriggerEditorPanel } from './TriggerEditorPanel';
import { TriggerRulesSection } from './TriggerRulesSection';
import { TriggersHelpCard } from './TriggersHelpCard';
import {
  INITIAL_TRIGGER_FILTERS,
  filterAndSortTriggers,
} from './trigger-list-utils';
import type { TriggerFilterValues } from './TriggerFilters';
import { useTriggerEditor } from './useTriggerEditor';

export function TriggersPageClient() {
  const hydrated = useHydrated();
  const triggersAll = useLiveTriggers();
  const characters = useCharacters();
  const animations = useAnimations();
  const [filters, setFilters] = useState<TriggerFilterValues>(
    INITIAL_TRIGGER_FILTERS,
  );
  const editor = useTriggerEditor(triggersAll);
  const triggers = useMemo(
    () => filterAndSortTriggers(triggersAll, characters, filters),
    [triggersAll, characters, filters],
  );

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading triggers…
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Live triggers"
        description="Map TikTok Live and YouTube events to a character animation, a spoken line, or both. Every matching trigger enqueues an action ordered by priority (highest first), then FIFO; the overlay runs them sequentially."
        actions={
          <>
            <Link href="/dashboard/live" className="dash-btn dash-btn--primary">
              <DashIcon name="live" size={15} />
              Open live studio
            </Link>
            <Link
              href="/dashboard/channels"
              className="dash-btn dash-btn--secondary"
            >
              <DashIcon name="channels" size={15} />
              Channels
            </Link>
          </>
        }
      />
      {editor.notice ? (
        <p
          role="status"
          className="mb-5 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2.5 text-[13px] font-semibold text-[#065f46]"
        >
          {editor.notice}
        </p>
      ) : null}
      {editor.actionError ? (
        <p
          role="alert"
          className="mb-5 border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2.5 text-[13px] font-semibold text-[#a3123d]"
        >
          {editor.actionError}
        </p>
      ) : null}
      <TriggersHelpCard />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
        <TriggerRulesSection
          triggersAll={triggersAll}
          triggers={triggers}
          characters={characters}
          animations={animations}
          editingId={editor.editingId}
          filters={filters}
          onFiltersChange={(patch) =>
            setFilters((current) => ({ ...current, ...patch }))
          }
          onClearFilters={() => setFilters(INITIAL_TRIGGER_FILTERS)}
          onToggle={editor.handleToggle}
          onDelete={editor.handleDelete}
          onEdit={editor.handleEdit}
        />
        <TriggerEditorPanel
          formRef={editor.formRef}
          editingTrigger={editor.editingTrigger}
          characters={characters}
          formVersion={editor.formVersion}
          onSaved={editor.handleSaved}
          onCancel={editor.resetForm}
        />
      </div>
    </div>
  );
}
