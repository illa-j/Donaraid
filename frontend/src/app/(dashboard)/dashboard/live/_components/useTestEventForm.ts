'use client';

import { useMemo } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
  createTestEventFormSchema,
  type TestEventFormValues,
} from '../../../_lib/schemas';
import { EVENT_PRESETS } from '../../../_lib/live';
import type { EventPreset } from '../../../_lib/live';
import type { StreamSession } from '../../../_lib/types';
import { firstPreset } from './helpers';

export function useTestEventForm(session: StreamSession) {
  const initial = firstPreset(session.platform, 'gift');
  const schema = useMemo(
    () => createTestEventFormSchema(session.platform),
    [session.platform],
  );
  const form = useForm<TestEventFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      event_type: initial.eventType,
      event_key: initial.key,
      event_name: initial.name,
      actor_username: 'demo_viewer',
      external_event_id: '',
      quantity: String(initial.quantity ?? 1),
      coin_value:
        initial.coinValue !== undefined ? String(initial.coinValue) : '',
      amount: initial.amount !== undefined ? String(initial.amount) : '',
      currency: initial.currency ?? 'USD',
    },
  });
  const eventType =
    useWatch({ control: form.control, name: 'event_type' }) ??
    initial.eventType;
  const eventKey =
    useWatch({ control: form.control, name: 'event_key' }) ?? initial.key;
  const presetsForType = EVENT_PRESETS[session.platform].filter(
    (preset) => preset.eventType === eventType,
  );

  const applyPreset = (preset: EventPreset, onClear?: () => void) => {
    onClear?.();
    form.clearErrors();
    form.setValue('event_type', preset.eventType, { shouldDirty: true });
    form.setValue('event_key', preset.key, { shouldDirty: true });
    form.setValue('event_name', preset.name, { shouldDirty: true });
    form.setValue('external_event_id', '', { shouldDirty: true });
    form.setValue('quantity', String(preset.quantity ?? 1), {
      shouldDirty: true,
    });
    form.setValue(
      'coin_value',
      preset.coinValue !== undefined ? String(preset.coinValue) : '',
      { shouldDirty: true },
    );
    form.setValue(
      'amount',
      preset.amount !== undefined ? String(preset.amount) : '',
      { shouldDirty: true },
    );
    form.setValue('currency', preset.currency ?? 'USD', { shouldDirty: true });
  };

  const applyKeyChange = (next: string) => {
    const preset = presetsForType.find(
      (item) => item.key.toLowerCase() === next.trim().toLowerCase(),
    );
    if (!preset) return;
    const current = form.getValues('event_name');
    const trimmed = current.trim().toLowerCase();
    const matchesAnyPresetName = EVENT_PRESETS[session.platform].some(
      (item) => item.name.toLowerCase() === trimmed,
    );
    if (!trimmed || matchesAnyPresetName) {
      form.setValue('event_name', preset.name, { shouldDirty: true });
    }
  };

  return {
    form,
    eventType,
    eventKey,
    presetsForType,
    applyPreset,
    applyKeyChange,
  };
}
