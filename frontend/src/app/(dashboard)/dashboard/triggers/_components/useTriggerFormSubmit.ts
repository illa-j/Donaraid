'use client';

import { useCallback } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useCreateTriggerMutation,
  useUpdateTriggerMutation,
} from '../../../_lib/api/mutations';
import type { TriggerFormValues } from '../../../_lib/schemas';
import type { LiveTrigger } from '../../../_lib/types';
import { buildTriggerInput } from './trigger-form-utils';

export function useTriggerFormSubmit({
  trigger,
  onSaved,
  onError,
  onClearError,
}: {
  readonly trigger: LiveTrigger | null;
  readonly onSaved: (message: string) => void;
  readonly onError: (message: string) => void;
  readonly onClearError: () => void;
}) {
  const createTrigger = useCreateTriggerMutation();
  const updateTrigger = useUpdateTriggerMutation();

  return useCallback(
    async (values: TriggerFormValues) => {
      onClearError();
      const input = buildTriggerInput(values);
      try {
        if (trigger) {
          await updateTrigger.mutateAsync({ id: trigger.id, patch: input });
        } else {
          await createTrigger.mutateAsync(input);
        }
        onSaved(trigger ? 'Trigger saved.' : 'Trigger created.');
      } catch (cause) {
        onError(toApiErrorMessage(cause));
      }
    },
    [createTrigger, onError, onClearError, onSaved, trigger, updateTrigger],
  );
}
